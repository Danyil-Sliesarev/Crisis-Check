import React, { useState } from "react";

export default function AccountForm({ mode, onAccount, onNavigate, checking }) {
  const registering = mode === "register";
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const password = form.get("password");
    setError("");

    if (registering && password !== form.get("confirmPassword")) {
      setError("Heslá sa nezhodujú.");
      return;
    }

    setBusy(true);
    try {
      const credentials = { username: form.get("username").trim(), password };
      if (registering) credentials.email = form.get("email").trim();
      await onAccount(mode, credentials);
    } catch (error) {
      setError(error.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="account-page">
      <button className="text-button account-back" onClick={() => onNavigate("home")}>← Domov</button>
      <h1 className="page-title">{registering ? "Vytvoriť účet" : "Prihlásenie"}</h1>
      {!registering && <p className="page-sub">Prihláste sa a pozrite si svoju históriu kontrol.</p>}
      <form className="account-fields" onSubmit={submit} onChange={() => setError("")}>
        <label htmlFor="account-name">{registering ? "Používateľské meno" : "Používateľské meno alebo e-mail"}</label>
        <input id="account-name" name="username" autoComplete="username" required
          minLength={3} maxLength={registering ? 30 : 254} pattern={registering ? "[a-zA-Z0-9_]+" : undefined}
          aria-describedby={registering ? "username-help" : undefined} />
        {registering && <p id="username-help" className="field-note">3–30 znakov. Použite písmená bez diakritiky, číslice alebo podčiarkovník.</p>}

        {registering && <>
          <label htmlFor="account-email">E-mail (nepovinný)</label>
          <input id="account-email" name="email" type="email" autoComplete="email" maxLength={254}
            aria-describedby="email-help" />
          <p id="email-help" className="field-note">Ak ho pridáte, môžete ho použiť na prihlásenie.</p>
        </>}

        <label htmlFor="account-password">Heslo</label>
        <div className="password-field">
          <input id="account-password" name="password" type={showPassword ? "text" : "password"}
            autoComplete={registering ? "new-password" : "current-password"}
            required minLength={8} maxLength={128}
            aria-describedby={registering ? "password-help" : undefined} />
          <button type="button" className="text-button" onClick={() => setShowPassword(value => !value)}>
            {showPassword ? "Skryť" : "Zobraziť"}
          </button>
        </div>
        {registering && <>
          <p id="password-help" className="field-note">Najmenej 8 znakov.</p>
          <label htmlFor="confirm-password">Zopakujte heslo</label>
          <input id="confirm-password" name="confirmPassword" type={showPassword ? "text" : "password"}
            autoComplete="new-password" required maxLength={128} />
        </>}

        {error && <p className="account-error" role="alert">{error}</p>}
        <button type="submit" className="primary account-submit" disabled={busy || checking}>
          {busy ? "Počkajte…" : registering ? "Registrovať sa" : "Prihlásiť sa"}
        </button>
      </form>
      <div className="account-switch">
        <span>{registering ? "Už máte účet?" : "Ešte nemáte účet?"}</span>
        <button type="button" className="text-button" disabled={busy}
          onClick={() => onNavigate(registering ? "login" : "register")}>
          {registering ? "Prihlásiť sa" : "Vytvoriť účet"}
        </button>
      </div>
    </section>
  );
}

export function ProfileAccount({ username, onAccount, onNavigate, checking }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function logout() {
    setBusy(true);
    setError("");
    try {
      await onAccount("logout");
    } catch (error) {
      setError(error.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="profile-panel profile-account">
      <div>
        <h2>{username ? `Účet: ${username}` : "Používateľský účet"}</h2>
        <p>{username ? "Kontroly sa ukladajú do vašej histórie." : "Pre vlastnú históriu kontrol sa prihláste alebo si vytvorte účet."}</p>
      </div>
      <div className="home-actions">
        {username ? <>
          <button className="primary" onClick={() => onNavigate("history")}>Moja história</button>
          <button className="secondary-button" disabled={busy || checking} onClick={logout}>Odhlásiť sa</button>
        </> : <>
          <button className="primary" onClick={() => onNavigate("login")}>Prihlásiť sa</button>
          <button className="secondary-button" onClick={() => onNavigate("register")}>Vytvoriť účet</button>
        </>}
      </div>
      {error && <p className="account-error" role="alert">{error}</p>}
    </section>
  );
}
