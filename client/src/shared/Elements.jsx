import React, { useEffect, useId, useRef } from "react";
import {
  AlertCircle,
  BookOpen,
  Check,
  Clapperboard,
  Disc3,
  Gamepad2,
  Loader2,
  Search,
  Tv2,
  X,
} from "lucide-react";

export const mediaIcons = {
  book: BookOpen,
  film: Clapperboard,
  series: Tv2,
  music: Disc3,
  game: Gamepad2,
};

export function Action({
  children,
  icon: Icon,
  tone = "",
  className = "",
  ...props
}) {
  return (
    <button
      type="button"
      className={`lib-action ${tone} ${className}`}
      {...props}
    >
      {Icon && <Icon size={17} aria-hidden="true" />}
      {children}
    </button>
  );
}

export function Problem({ message }) {
  return message ? (
    <div className="lib-problem" role="alert">
      <AlertCircle size={18} />
      <span>{message}</span>
    </div>
  ) : null;
}

export function Busy({ text = "Opening your collection…" }) {
  return (
    <div className="lib-loading" role="status">
      <Loader2 className="turning" size={22} />
      <span>{text}</span>
    </div>
  );
}

export function SearchInput({
  value,
  setValue,
  placeholder = "Search titles, creators, or tags…",
  label = "Search library",
}) {
  return (
    <label className="lib-search">
      <Search size={18} aria-hidden="true" />
      <span className="visually-hidden">{label}</span>
      <input
        type="search"
        value={value}
        onChange={(event) => setValue(event.target.value)}
        placeholder={placeholder}
      />
      {value && (
        <button
          type="button"
          onClick={() => setValue("")}
          aria-label="Clear search"
        >
          <X size={15} />
        </button>
      )}
    </label>
  );
}

export function InputField({ label, children, note }) {
  const id = useId();
  return (
    <div className="lib-field">
      <label htmlFor={id}>{label}</label>
      {React.cloneElement(children, {
        id,
        "aria-describedby": note ? `${id}-note` : undefined,
      })}
      {note && <small id={`${id}-note`}>{note}</small>}
    </div>
  );
}

export function Modal({ heading, children, close, large = false }) {
  const ref = useRef(null);
  const currentClose = useRef(close);
  currentClose.current = close;
  const id = useId();
  useEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    const cancel = (event) => {
      event.preventDefault();
      currentClose.current();
    };
    dialog.addEventListener("cancel", cancel);
    return () => {
      dialog.removeEventListener("cancel", cancel);
      dialog.close();
    };
  }, []);
  return (
    <dialog
      ref={ref}
      className={`lib-modal ${large ? "large" : ""}`}
      aria-labelledby={id}
      onClick={(event) => {
        if (event.target === event.currentTarget) close();
      }}
    >
      <div className="lib-modal-heading">
        <h2 id={id}>{heading}</h2>
        <Action
          tone="quiet icon"
          icon={X}
          aria-label="Close dialog"
          onClick={close}
        />
      </div>
      {children}
    </dialog>
  );
}

export function Confirmation({
  heading,
  children,
  confirm,
  close,
  busy,
  label = "Remove",
}) {
  return (
    <Modal heading={heading} close={() => !busy && close()}>
      <div className="lib-modal-body">
        <p>{children}</p>
      </div>
      <div className="lib-modal-foot">
        <Action disabled={busy} onClick={close}>
          Keep it
        </Action>
        <Action disabled={busy} tone="destructive" onClick={confirm}>
          {busy ? "Removing…" : label}
        </Action>
      </div>
    </Modal>
  );
}

export function Blank({ icon: Icon = BookOpen, heading, children, action }) {
  return (
    <div className="lib-blank">
      <Icon size={36} strokeWidth={1.2} />
      <h2>{heading}</h2>
      <p>{children}</p>
      {action}
    </div>
  );
}

export function Notification({ message, close }) {
  useEffect(() => {
    if (message) {
      const timer = setTimeout(close, 5000);
      return () => clearTimeout(timer);
    }
  }, [message]);
  return message ? (
    <div className="lib-notification" role="status">
      <Check size={17} />
      <span>{message}</span>
      <button onClick={close} aria-label="Dismiss notification">
        <X size={15} />
      </button>
    </div>
  ) : null;
}
