import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/ui";

const badge = cva(
  "inline-flex items-center gap-1 border px-2 py-[1px] font-mono text-[11px] font-semibold uppercase tracking-[0.08em] rounded-sm",
  {
    variants: {
      tone: {
        verified: "border-verified text-verified",
        unverified: "border-unverified text-unverified",
        blocked: "border-blocked text-blocked",
        neutral: "border-rule text-steel",
      },
    },
    defaultVariants: { tone: "neutral" },
  },
);

export type BadgeProps = React.HTMLAttributes<HTMLSpanElement> & VariantProps<typeof badge>;

export function Badge({ className, tone, ...props }: BadgeProps) {
  return <span className={cn(badge({ tone }), className)} {...props} />;
}
