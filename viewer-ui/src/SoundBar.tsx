// Full-width bar shown until the first click or key press turns the browser's sound on (spec V3).
export function SoundBar({ onUnlock }: { onUnlock: () => void }) {
  return (
    <button type="button" className="sound-bar" data-testid="sound-bar" onClick={onUnlock}>
      Click to turn the sound on
    </button>
  );
}
