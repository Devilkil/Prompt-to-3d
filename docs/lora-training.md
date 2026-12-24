# LoRA training

A LoRA is a small add-on that changes how SDXL draws. Here it can make concept images easier to turn into 3D, for example cleaner product shots. It does not change Hunyuan3D.

The repository contains the scripts for this, but no trained LoRA and no measured improvement. Compare before you keep one.

## 1. Collect images

Create a starting set with SDXL, in `PT3-backend`:

```bash
python scripts/generate_sdxl_dataset.py --output-dir /root/datasets/products-props --max-images 50 --view front --no-shadows
```

The script writes the images and a `metadata.jsonl` file with captions. Remove the poor ones. Admins can also label finished jobs in the app and export the list from `/admin/training/examples.csv`.

Only train on images you have the right to use, and check the model licences: the Hunyuan3D licence does not allow its outputs to be used to improve other AI models.

## 2. Train

On a Linux GPU server with [Diffusers](https://github.com/huggingface/diffusers) cloned and Accelerate installed:

```bash
export DIFFUSERS_DIR=/root/diffusers
export TRAIN_DATA_DIR=/root/datasets/products-props
export OUTPUT_ROOT=/root/training/sdxl-lora
bash PT3-backend/scripts/start_sdxl_lora_bg.sh
```

Training continues in the background. Check or stop it with:

```bash
bash PT3-backend/scripts/lora_bg_status.sh
bash PT3-backend/scripts/stop_sdxl_lora_bg.sh
```

## 3. Compare

Run the same 50 prompts without and with the LoRA. The backend must be running:

```bash
export PT3_BENCHMARK_USER=<your user ID>
export PT3_BENCHMARK_PASSWORD=<your password>
python PT3-backend/scripts/run_quality_benchmark.py --quality-preset balanced
```

Look at image quality, missing parts, failed jobs and time. Keep the LoRA only if the results are better.

## 4. Use it

```ini
SDXL_LORA_PATH=/absolute/path/to/lora
SDXL_LORA_SCALE=1.0
```

Restart the backend. Lower the scale if the style is too strong.
