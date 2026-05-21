type Props = {
  label?: string;
  className?: string;
  size?: "sm" | "md";
};

const sizeClass = { sm: "h-4 w-4 border-2", md: "h-6 w-6 border-2" };

export function LoadingSpinner({ label, className = "", size = "md" }: Props) {
  return (
    <div className={`flex items-center gap-2 text-sm text-muted ${className}`} role="status">
      <span
        className={`inline-block animate-spin rounded-full border-muted border-t-accent ${sizeClass[size]}`}
        aria-hidden
      />
      {label ? <span>{label}</span> : null}
    </div>
  );
}
