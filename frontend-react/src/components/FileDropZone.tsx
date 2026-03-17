import { useCallback, useRef, useState } from "react";

interface Props {
  label: string;
  accept: string;
  multiple?: boolean;
  files: File[];
  onChange: (files: File[]) => void;
}

export default function FileDropZone({ label, accept, multiple = false, files, onChange }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const dropped = Array.from(e.dataTransfer.files);
      onChange(multiple ? [...files, ...dropped] : dropped.slice(0, 1));
    },
    [files, multiple, onChange]
  );

  const handleChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const selected = Array.from(e.target.files ?? []);
      onChange(multiple ? [...files, ...selected] : selected);
      e.target.value = "";
    },
    [files, multiple, onChange]
  );

  const remove = (index: number) => {
    onChange(files.filter((_, i) => i !== index));
  };

  return (
    <div
      className={`drop-zone ${dragOver ? "drop-zone--active" : ""}`}
      onDragOver={(e) => {
        e.preventDefault();
        setDragOver(true);
      }}
      onDragLeave={() => setDragOver(false)}
      onDrop={handleDrop}
      onClick={() => inputRef.current?.click()}
    >
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        multiple={multiple}
        onChange={handleChange}
        hidden
      />
      <div className="drop-zone__prompt">
        <span className="drop-zone__icon">+</span>
        <span>{label}</span>
      </div>
      {files.length > 0 && (
        <ul className="drop-zone__files" onClick={(e) => e.stopPropagation()}>
          {files.map((f, i) => (
            <li key={`${f.name}-${i}`}>
              <span className="drop-zone__filename">{f.name}</span>
              <button className="drop-zone__remove" onClick={() => remove(i)} title="Remove">
                &times;
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
