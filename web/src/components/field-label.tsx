/**
 * Visible label for a form control. Unmarked means optional; a required field gets the red `*`
 * (decorative) plus a screen-reader word, as in the ParsPardaz platforms' FieldLabel.
 */
export function FieldLabel({
  htmlFor,
  required = false,
  children,
  className = "",
}: {
  htmlFor: string;
  required?: boolean;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <label htmlFor={htmlFor} className={`font-bold text-ink ${className}`}>
      {children}
      {required && (
        <>
          <span className="ms-1 text-flag" aria-hidden="true">
            *
          </span>
          <span className="sr-only"> (الزامی)</span>
        </>
      )}
    </label>
  );
}

/** One muted line explaining the red asterisk, shown once on a form with required fields. */
export function RequiredLegend() {
  return (
    <p className="text-xs text-ink-3">
      <span className="text-flag" aria-hidden="true">
        *
      </span>{" "}
      یعنی پر کردنِ این بخش الزامی است.
    </p>
  );
}
