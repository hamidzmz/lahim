/**
 * Persian prose that mentions Latin tokens (part numbers, packages: ATMEGA328P, TO-220, ESP32).
 * Each token is isolated left-to-right so digits and hyphens never jump around in the RTL line.
 */
const TOKEN = /([A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*)/g;

export function LatinText({ children }: { children: string }) {
  const parts = children.split(TOKEN);
  return (
    <>
      {parts.map((part, i) =>
        i % 2 === 1 ? (
          <bdi key={i} className="ltr" translate="no">
            {part}
          </bdi>
        ) : (
          part
        ),
      )}
    </>
  );
}
