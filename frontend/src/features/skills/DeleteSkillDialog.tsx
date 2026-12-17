import { useEffect, useRef, useState } from "react";

interface DeleteSkillDialogProps {
  skillName: string;
  onConfirm: () => Promise<void>;
  onClose: () => void;
}

/**
 * Modal confirmation for permanent deletion. Focus starts on Cancel; Escape and Cancel close it
 * without deleting; the parent returns focus to the Delete button.
 */
export function DeleteSkillDialog({ skillName, onConfirm, onClose }: DeleteSkillDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    // showModal makes the rest of the page inert, which keeps focus inside the dialog.
    dialog?.showModal();
    return () => dialog?.close();
  }, []);

  async function confirm() {
    setPending(true);
    setError(null);
    try {
      await onConfirm();
    } catch (caught) {
      setPending(false);
      setError(caught instanceof Error ? caught.message : "The skill could not be deleted.");
    }
  }

  return (
    <dialog
      ref={dialogRef}
      className="dialog"
      aria-labelledby="delete-title"
      aria-describedby="delete-description"
      onCancel={(event) => {
        event.preventDefault();
        if (!pending) onClose();
      }}
    >
      <h2 id="delete-title">Delete “{skillName}”?</h2>
      <p id="delete-description">
        This permanently deletes the skill and its progress. It cannot be undone.
      </p>
      {error && (
        <p className="notice error" role="alert">
          {error}
        </p>
      )}
      <div className="actions">
        <button type="button" className="secondary" autoFocus onClick={onClose} disabled={pending}>
          Cancel
        </button>
        <button type="button" className="danger" onClick={confirm} disabled={pending}>
          {pending ? "Deleting…" : "Delete skill"}
        </button>
      </div>
    </dialog>
  );
}
