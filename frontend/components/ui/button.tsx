import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";
const variants = cva(
  "inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold disabled:opacity-50 transition-colors",
  {
    variants: {
      variant: {
        default: "bg-primary text-white hover:bg-emerald-800",
        outline: "border border-neutral-200 bg-white hover:bg-neutral-50",
        ghost: "hover:bg-emerald-50",
      },
    },
    defaultVariants: { variant: "default" },
  },
);
export function Button({
  asChild,
  variant,
  className,
  ...props
}: React.ComponentProps<"button"> &
  VariantProps<typeof variants> & { asChild?: boolean }) {
  const Tag = asChild ? Slot : "button";
  return <Tag className={cn(variants({ variant }), className)} {...props} />;
}
