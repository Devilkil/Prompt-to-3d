import * as React from 'react'
import { Slot } from '@radix-ui/react-slot'
import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/lib/utils'

const buttonVariants = cva(
  'inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-2xl text-sm font-normal transition-all duration-200 disabled:pointer-events-none disabled:opacity-50 cursor-pointer border font-sans',
  {
    variants: {
      variant: {
        default:
          'bg-[var(--btn-dark)] border-[var(--btn-border)] text-[var(--text-light)] hover:-translate-y-px hover:bg-[rgba(255,250,242,0.1)] hover:border-[rgba(255,250,242,0.22)]',
        primary:
          'bg-gradient-to-b from-[var(--accent-cream)] to-[var(--accent-cream-strong)] text-[#233129] border-transparent shadow-[0_10px_24px_rgba(226,210,178,0.22)] hover:bg-gradient-to-b hover:from-[#f5edde] hover:to-[#ebddc0] hover:-translate-y-px',
        ghost:
          'border-transparent bg-transparent text-[var(--text-light)] hover:bg-[rgba(255,250,242,0.08)]',
      },
      size: {
        default: 'h-12 px-5',
        sm: 'h-9 px-4 text-xs',
        lg: 'h-14 px-7',
      },
    },
    defaultVariants: {
      variant: 'default',
      size: 'default',
    },
  }
)

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : 'button'
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        {...props}
      />
    )
  }
)
Button.displayName = 'Button'

export { Button, buttonVariants }
