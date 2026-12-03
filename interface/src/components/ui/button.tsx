import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/ui";

const button = cva(
  "inline-flex items-center justify-center gap-2 rounded-sm font-mono text-[12px] uppercase tracking-[0.08em] transition-colors disabled:opacity-50 disabled:cursor-not-allowed",
  {
    variants: {
      variant: {
        solid: "bg-ink text-paper px-3 py-1.5 hover:bg-steel",
        quiet: "border border-rule text-ink px-3 py-1.5 hover:bg-panel",
      },
    },
    defaultVariants: { variant: "quiet" },
  },
);

export type ButtonProps = React.ButtonHTMLAttributes<HTMLButtonElement> &
  VariantProps<typeof button>;

export function Button({ className, variant, ...props }: ButtonProps) {
  return <button className={cn(button({ variant }), className)} {...props} />;
}
