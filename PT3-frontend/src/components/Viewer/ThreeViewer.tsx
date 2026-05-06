import { forwardRef, useEffect, useImperativeHandle, useRef } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { GLB_BY_ID_URL, LATEST_GLB_URL } from '@/constant'
import type { ViewerHandle } from '@/types'

interface ThreeViewerProps {
  onStatusChange: (msg: string) => void
  onRotationChange: (msg: string) => void
  onModelLoaded: () => void
}

const ThreeViewer = forwardRef<ViewerHandle, ThreeViewerProps>(
  ({ onStatusChange, onRotationChange, onModelLoaded }, ref) => {
    const canvasRef = useRef<HTMLCanvasElement>(null)
    const wrapRef = useRef<HTMLDivElement>(null)
    const rendererRef = useRef<THREE.WebGLRenderer | null>(null)
    const sceneRef = useRef<THREE.Scene | null>(null)
    const cameraRef = useRef<THREE.PerspectiveCamera | null>(null)
    const controlsRef = useRef<OrbitControls | null>(null)
    const loaderRef = useRef<GLTFLoader>(new GLTFLoader())
    const currentModelRef = useRef<THREE.Object3D | null>(null)
    const animFrameRef = useRef<number>(0)
    const userInteractingRef = useRef(false)
    const rotationTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)

    function disposeCurrentModel() {
      if (!currentModelRef.current || !sceneRef.current) return
      currentModelRef.current.traverse((child) => {
        const mesh = child as THREE.Mesh
        if (mesh.isMesh) {
          mesh.geometry?.dispose()
          const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material]
          mats.forEach((m) => {
            if (m && typeof m === 'object') {
              Object.values(m).forEach((v) => { if (v instanceof THREE.Texture) v.dispose() })
              m.dispose?.()
            }
          })
        }
      })
      sceneRef.current.remove(currentModelRef.current)
      currentModelRef.current = null
    }

    function centerAndFrame(object3D: THREE.Object3D) {
      const camera = cameraRef.current!
      const controls = controlsRef.current!
      const box = new THREE.Box3().setFromObject(object3D)
      const size = new THREE.Vector3()
      const center = new THREE.Vector3()
      box.getSize(size)
      box.getCenter(center)

      object3D.position.x -= center.x
      object3D.position.y -= box.min.y
      object3D.position.z -= center.z

      const maxDim = Math.max(size.x, size.y, size.z) || 1
      const dist = maxDim * 2.3
      camera.position.set(dist * 1.05, dist * 0.78, dist * 1.08)
      controls.target.set(0, size.y * 0.45, 0)
      controls.minDistance = Math.max(maxDim * 0.7, 0.4)
      controls.maxDistance = Math.max(maxDim * 7, 5)
      controls.update()
    }

    async function loadGLBFromUrl(url: string) {
      const gltf = await new Promise<{ scene: THREE.Object3D }>((resolve, reject) => {
        loaderRef.current.load(url, resolve as any, undefined, reject)
      })
      disposeCurrentModel()
      currentModelRef.current = gltf.scene

      // Keep original PBR materials/textures from GLB — do NOT override them
      currentModelRef.current.traverse((child) => {
        const mesh = child as THREE.Mesh
        if (mesh.isMesh) {
          mesh.castShadow = true
          mesh.receiveShadow = true
          // Ensure textures use correct color space
          const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material]
          mats.forEach((m) => {
            if (m instanceof THREE.MeshStandardMaterial) {
              if (m.map) m.map.colorSpace = THREE.SRGBColorSpace
              if (m.emissiveMap) m.emissiveMap.colorSpace = THREE.SRGBColorSpace
              m.needsUpdate = true
            }
          })
        }
      })

      sceneRef.current!.add(currentModelRef.current)
      centerAndFrame(currentModelRef.current)
      onModelLoaded()
    }

    useImperativeHandle(ref, () => ({
      async loadGLBByJob(jobId: string) {
        const url = `${GLB_BY_ID_URL}/${jobId}.glb?t=${Date.now()}`
        try {
          await loadGLBFromUrl(url)
          onStatusChange('done')
          return true
        } catch {
          onStatusChange('error loading model')
          return false
        }
      },
      async loadLatestGLB() {
        const url = `${LATEST_GLB_URL}?t=${Date.now()}`
        try {
          const probe = await fetch(url, { method: 'HEAD' })
          if (!probe.ok) { onStatusChange('ready'); return }
        } catch { onStatusChange('ready'); return }
        try {
          await loadGLBFromUrl(url)
          onStatusChange('loaded')
        } catch { onStatusChange('ready') }
      },
    }))

    useEffect(() => {
      const canvas = canvasRef.current!
      const wrap = wrapRef.current!

      const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false })
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
      renderer.outputColorSpace = THREE.SRGBColorSpace
      renderer.toneMapping = THREE.ACESFilmicToneMapping
      renderer.toneMappingExposure = 1.1
      renderer.shadowMap.enabled = true
      renderer.shadowMap.type = THREE.PCFSoftShadowMap
      rendererRef.current = renderer

      // HDRI environment — drives PBR reflections on metallic/glass/glossy materials
      const pmrem = new THREE.PMREMGenerator(renderer)
      pmrem.compileEquirectangularShader()
      const envMap = pmrem.fromScene(new RoomEnvironment(renderer), 0.04)
      pmrem.dispose()

      const scene = new THREE.Scene()
      scene.background = new THREE.Color(0xf2f1ee)
      scene.environment = envMap.texture
      sceneRef.current = scene

      const camera = new THREE.PerspectiveCamera(42, 1, 0.01, 1000)
      camera.position.set(2.8, 1.9, 2.9)
      cameraRef.current = camera

      const controls = new OrbitControls(camera, renderer.domElement)
      controls.enableDamping = true
      controls.enablePan = false
      controls.autoRotate = true
      controls.autoRotateSpeed = 1.1
      controls.target.set(0, 0.85, 0)
      controlsRef.current = controls

      controls.addEventListener('start', () => {
        userInteractingRef.current = true
        controls.autoRotate = false
        onRotationChange('rotate — off')
      })
      controls.addEventListener('end', () => {
        userInteractingRef.current = false
        if (rotationTimerRef.current) clearTimeout(rotationTimerRef.current)
        rotationTimerRef.current = setTimeout(() => {
          if (!userInteractingRef.current) {
            controls.autoRotate = true
            onRotationChange('rotate — on')
          }
        }, 1200)
      })

      // Lighting — balanced for textured PBR models
      scene.add(new THREE.AmbientLight(0xffffff, 1.2))
      const hemi = new THREE.HemisphereLight(0xffffff, 0xe8e4dc, 1.4)
      hemi.position.set(0, 8, 0)
      scene.add(hemi)

      const addDir = (intensity: number, x: number, y: number, z: number, shadows = false) => {
        const l = new THREE.DirectionalLight(0xffffff, intensity)
        l.position.set(x, y, z)
        if (shadows) {
          l.castShadow = true
          l.shadow.mapSize.set(2048, 2048)
          l.shadow.camera.near = 0.1
          l.shadow.camera.far = 50
          l.shadow.camera.top = l.shadow.camera.right = 5
          l.shadow.camera.bottom = l.shadow.camera.left = -5
          l.shadow.bias = -0.001
        }
        scene.add(l)
      }
      addDir(1.8, 5, 8, 6, true)
      addDir(1.0, -5, 4, 3)
      addDir(0.8, 0, 3, -7)

      // Floor + subtle grid
      const floor = new THREE.Mesh(
        new THREE.PlaneGeometry(20, 20),
        new THREE.MeshStandardMaterial({ color: 0xe8e6e2, roughness: 1, metalness: 0 })
      )
      floor.rotation.x = -Math.PI / 2
      floor.receiveShadow = true
      scene.add(floor)
      const grid = new THREE.GridHelper(20, 40, 0xc8c8c3, 0xd5d3ce)
      grid.position.y = 0.001
      scene.add(grid)

      const resize = () => {
        const rect = wrap.getBoundingClientRect()
        renderer.setSize(rect.width, rect.height, false)
        camera.aspect = rect.width / rect.height
        camera.updateProjectionMatrix()
      }
      resize()
      window.addEventListener('resize', resize)

      const animate = () => {
        animFrameRef.current = requestAnimationFrame(animate)
        controls.update()
        renderer.render(scene, camera)
      }
      animate()

      return () => {
        cancelAnimationFrame(animFrameRef.current)
        window.removeEventListener('resize', resize)
        if (rotationTimerRef.current) clearTimeout(rotationTimerRef.current)
        controls.dispose()
        renderer.dispose()
      }
    }, [])

    return (
      <div ref={wrapRef} className="relative w-full h-full">
        <canvas ref={canvasRef} className="w-full h-full block" />
      </div>
    )
  }
)

ThreeViewer.displayName = 'ThreeViewer'
export default ThreeViewer
