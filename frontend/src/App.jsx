
import React, { useEffect, useState } from "react";
import { districtLabel } from "./districts";
import AccountForm, { ProfileAccount } from "./AccountForm";
import { LocalProfile, NoticeCategories, SourceStatus, VerificationGuide, WeatherAvailability, WeatherPage, useWarningCenter } from "./WarningCenter";

import {
  AlertTriangle,
  ArrowRight,
  Bell,
  CheckCircle2,
  ChevronLeft,
  Clock3,
  ExternalLink,
  House,
  Info,
  Search,
  ShieldAlert,
  ShieldCheck,
  UserRound,
  XCircle
} from "lucide-react";




const navigation = [
  { key: "home", label: "Domov", Icon: House },
  { key: "weather", label: "Výstrahy", Icon: Bell },
  { key: "check", label: "Overiť", Icon: Search },
  { key: "history", label: "História", Icon: Clock3 },
  { key: "profile", label: "Profil", Icon: UserRound }
];




const statusOptions = {
  "Potvrdené": {
    label: "Oficiálna výstraha",
    className: "verified",
    Icon: CheckCircle2
  },

  "Nepotvrdené": {
    label: "Nepotvrdené",
    className: "pending",
    Icon: AlertTriangle
  },

  "Vyvrátené": {
    label: "Vyvrátené",
    className: "rejected",
    Icon: XCircle
  }
};




async function requestApi(path, options = {}) {
  const response = await fetch(`/api${path}`, options);

  if (!response.ok) {
    let message = "Nepodarilo sa načítať údaje.";

    try {
      const data = await response.json();

      if (typeof data.detail === "string") {
        message = data.detail;
      }
    } catch {
      
    }

    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return response.json();
}




function normalizeSearch(text) {
  return text.toLocaleLowerCase("sk").normalize("NFD").replace(/\p{M}/gu, "");
}


function formatDate(value) {
  if (!value) {
    return "";
  }

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return date.toLocaleDateString("sk-SK", {
    day: "numeric",
    month: "short",
    year: "numeric"
  });
}




function Status({ value }) {
  const status =
    statusOptions[value] || statusOptions["Nepotvrdené"];

  const Icon = status.Icon;

  return (
    <span className={`status ${status.className}`}>
      <Icon size={13} />
      {status.label}
    </span>
  );
}




function AlertCard({ alert, onClick }) {
  return (
    <li>
      <button className="alert-card" onClick={onClick}>
        <span className="alert-card-top">
          <span>{alert.category}</span>
          <Status value={alert.status} />
        </span>
        <strong className="alert-title">{alert.title}</strong>
        <span className="alert-description">{alert.description}</span>
        <span className="alert-card-foot">
          <span>{alert.place || alert.region}{alert.published_at && ` · ${formatDate(alert.published_at)}`}</span>
          <ArrowRight size={17} aria-hidden="true" />
        </span>
      </button>
    </li>
  );
}

function HomePage({
  query,
  setQuery,
  filteredAlerts,
  category,
  setCategory,
  weather,
  onNavigate,
  onSelectAlert
}) {
  function resetFilters() {
    setQuery("");
    setCategory("Všetky");
  }

  return (
    <>
      <header className="home-heading">
        <div className="home-intro">
          <h1>Výstrahy a oznamy<br className="home-break" /> pre vašu oblasť</h1>
          <p>Počasie na Slovensku, dopravné obmedzenia a hlásenia o vode v Košiciach.</p>
          <div className="home-actions">
            <button className="primary" onClick={() => onNavigate("weather")}>Pozrieť výstrahy <ArrowRight size={17} /></button>
            <button className="secondary-button" onClick={() => onNavigate("check")}>Overiť správu</button>
          </div>
        </div>
        <aside className="home-location" aria-label="Sledovaná oblasť">
          <p>Sledovaná oblasť</p>
          <h2>{districtLabel(weather.profile.district)}</h2>
          <button className="text-button" onClick={() => onNavigate("profile")}>Zmeniť okres <ArrowRight size={15} /></button>
        </aside>
      </header>

      <div className="section-head">
        <h2>Aktuálne oznámenia</h2>
        {(query || category !== "Všetky") && (
          <button className="text-button" onClick={resetFilters}>Zrušiť filtre</button>
        )}
      </div>
      <div className="filters">
        <div className="searchbox">
          <Search size={18} />

          <input
            type="search"
            aria-label="Hľadať podľa názvu alebo regiónu"
            placeholder="Napríklad: palackeho, kosice"
            value={query}
            onChange={event => setQuery(event.target.value)}
          />
        </div>

      </div>
      <NoticeCategories value={category} onChange={setCategory} district={weather.profile.district} />
      <WeatherAvailability center={weather} />
      <SourceStatus sources={weather.sources} />
      <ul className="alert-grid">
        {filteredAlerts.map(alert => (
          <AlertCard key={alert.id} alert={alert} onClick={() => onSelectAlert(alert)} />
        ))}
      </ul>

      {weather.feedUnavailable && (
        <p className="error" role="status">Zdroje oznámení sú dočasne nedostupné.
          {filteredAlerts.length > 0 && " Zobrazené výstrahy sú z posledného úspešného načítania."}
        </p>
      )}
      {!weather.snapshot && weather.loading && <p className="empty">Načítavam výstrahy…</p>}
      {weather.snapshot && !weather.loading && !weather.feedUnavailable && filteredAlerts.length === 0 && (
        <p className="empty">Dostupné zdroje pre tento výber neuvádzajú žiadne oznámenia.</p>
      )}
    </>
  );
}




function AlertDetail({ alert, onBack }) {
  return (
    <>
      <button
        className="back"
        onClick={onBack}
      >
        <ChevronLeft size={18} />
        Späť na upozornenia
      </button>

      <div className="detail-card">
        <div className="eyebrow">
          DETAIL UPOZORNENIA
        </div>

        <Status value={alert.status} />

        <h1>{alert.title}</h1>

        <p className="detail-description">
          {alert.description}
        </p>

        <div className="detail-grid">
          <div>
            <span>Kategória</span>
            <strong>{alert.category}</strong>
          </div>

          <div>
            <span>Lokalita</span>
            <strong>{alert.region}</strong>
          </div>

          <div>
            <span>Dátum</span>
            <strong>
              {formatDate(alert.published_at) || "Neuvedené"}
            </strong>
          </div>

          <div>
            <span>Zdroj</span>
            <strong>
              {alert.source_name || "Neuvedený"}
            </strong>
          </div>
        </div>

        {alert.source_url?.startsWith("https://") && (
          <a
            className="source-link"
            href={alert.source_url}
            target="_blank"
            rel="noreferrer"
          >
            Otvoriť pôvodný zdroj
            <ExternalLink size={16} />
          </a>
        )}

      </div>
    </>
  );
}




function CheckPage({
  message,
  setMessage,
  checking,
  result,
  onVerify,
  onSelectAlert
}) {
  return (
    <>
      <div className="eyebrow">
        OVEROVANIE INFORMÁCIÍ
      </div>

      <h1 className="page-title">
        Overiť správu
      </h1>

      <p className="page-sub">
        Nie ste si istí správou, ktorú ste dostali?
        Zadajte text alebo kľúčové slová, napríklad palackeho, a vyhľadajte
        súvisiace oznámenia z dostupných zdrojov.
      </p>

      <div className="check-layout">
        <form
          className="check-panel"
          onSubmit={onVerify}
        >
          <div className="form-heading">
            <span className="form-icon">
              <Search size={24} />
            </span>

            <div>
              <h2>Kontrola správy</h2>

              <p>
                Vyhľadajte podobné informácie
                v aktuálnych oznámeniach.
              </p>
            </div>
          </div>

          <label htmlFor="message">
            Text správy
          </label>

          <textarea
            id="message"
            rows={7}
            maxLength={2000}
            placeholder="Sem vložte text správy..."
            value={message}
            onChange={event => setMessage(event.target.value)}
          />

          <div className="textarea-foot">
            {message.length} / 2000 znakov
          </div>

          <button
            className="primary wide"
            type="submit"
            disabled={checking || !message.trim()}
          >
            {checking
              ? "Kontrolujem..."
              : "Skontrolovať správu"}

            <ArrowRight size={18} />
          </button>
        </form>

        <VerificationGuide />
      </div>

      {result && (
        <div className="result">
          <div className="eyebrow">
            VÝSLEDOK KONTROLY
          </div>

          {result.unavailable_sources?.length > 0 && (
            <p role="status">Pri porovnaní neboli dostupné: {result.unavailable_sources.join(", ")}.</p>
          )}
          {result.match ? (
            <>
              <Status value={result.match.status} />

              <h2>
                Našli sme podobný záznam
              </h2>

              <h3>{result.match.title}</h3>

              {typeof result.similarity === "number" && (
                <p>
                  Textová podobnosť:{" "}
                  {Math.round(result.similarity * 100)} %
                </p>
              )}

              <button
                className="text-button"
                onClick={() => onSelectAlert(result.match)}
              >
                Zobraziť detail
                <ArrowRight size={16} />
              </button>
            </>
          ) : (
            <>
              <span className="status pending">
                <AlertTriangle size={14} />
                Nenašla sa zhoda
              </span>

              <h2>
                Nenašli sme podobnú správu
              </h2>

              <p>
                Žiadny dostupný záznam nedosiahol
                požadovanú mieru podobnosti.
                Skúste overiť informácie
                aj z iných zdrojov.
              </p>
            </>
          )}

          <div className="notice">
            <Info size={17} />

            <span>
              Nájdená podobnosť sama osebe
              nepotvrdzuje pravdivosť správy.
            </span>
          </div>
        </div>
      )}
    </>
  );
}




function HistoryPage({ history, onNavigate }) {
  return (
    <>
      <header className="history-heading">
        <h1 className="page-title">História overení</h1>
        <button className="primary" onClick={() => onNavigate("check")}>Overiť správu</button>
      </header>

      {history.length === 0 ? (
        <p className="empty">Zatiaľ nemáte žiadne overenia.</p>
      ) : (
        <ol className="history-list" aria-label="Uložené kontroly">
          {history.map(item => (
            <li className="history-row" key={item.id}>
              <div>
                <div className="history-meta">
                  <time dateTime={item.checked_at} className="history-date">{formatDate(item.checked_at)}</time>
                  <span className={item.matched_title ? "history-result matched" : "history-result"}>
                    {item.matched_title ? "Našla sa zhoda" : "Bez zhody"}
                  </span>
                </div>
                <h2>{item.query}</h2>
                {item.matched_title && <p>Podobný záznam: {item.matched_title}</p>}
              </div>
            </li>
          ))}
        </ol>
      )}
    </>
  );
}


export default function App() {
  const center = useWarningCenter();
  const [page, setPage] = useState("home");


  const [history, setHistory] = useState([]);
  const [username, setUsername] = useState(null);
  const [historyVersion, setHistoryVersion] = useState(0);
  const [historyLoading, setHistoryLoading] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [selectedAlert, setSelectedAlert] = useState(null);

  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("Všetky");

  const [message, setMessage] = useState("");
  const [checking, setChecking] = useState(false);
  const [result, setResult] = useState(null);


  

  async function loadData() {
    setError("");

    try {
      const account = await requestApi("/account");
      setUsername(account.username);
    } catch (error) {
      setError(error.message);
    } finally {
      setLoading(false);
    }
  }


  useEffect(() => {
    loadData();
  }, []);


  

  useEffect(() => {
    if (!username) return;
    const controller = new AbortController();
    setHistoryLoading(true);
    requestApi("/history", { signal: controller.signal })
      .then(items => {
        if (!controller.signal.aborted) setHistory(items);
      })
      .catch(error => {
        if (controller.signal.aborted) return;
        if (error.status === 401) {
          setUsername(null);
          setHistory([]);
        } else {
          setError(error.message);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setHistoryLoading(false);
      });
    return () => controller.abort();
  }, [username, historyVersion]);

  async function changeAccount(action, credentials) {
    const account = await requestApi(`/${action}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(credentials),
    });
    setHistory([]);
    setMessage("");
    setResult(null);
    setError("");
    setUsername(account.username ?? null);
    if (account.username) {
      setHistoryLoading(true);
      setHistoryVersion(version => version + 1);
      navigate("history");
    } else {
      setHistoryLoading(false);
    }
  }

  useEffect(() => {
    setQuery("");
    setCategory("Všetky");
  }, [center.profile.district]);

  const alerts = center.warnings.map(item => ({ ...item, published_at: item.updated_at }));

  const keywords = normalizeSearch(query).match(/[\p{L}\p{N}_]+/gu) || [];
  const filteredAlerts = alerts.filter(alert => {
    if (category !== "Všetky" && alert.category !== category) return false;
    const searchText = normalizeSearch(
      [alert.title, alert.description, alert.region, alert.place].filter(Boolean).join(" ")
    );
    return keywords.every(word => searchText.includes(word));
  });


  function navigate(nextPage) {
    setPage(nextPage);
    setSelectedAlert(null);

    window.scrollTo({
      top: 0,
      behavior: "smooth"
    });
  }


  

  function selectAlert(alert) {
    setSelectedAlert(alert);

    window.scrollTo({
      top: 0,
      behavior: "smooth"
    });
  }


  

  async function verifyMessage(event) {
    event.preventDefault();

    const text = message.trim();

    if (!text) {
      return;
    }

    setChecking(true);
    setError("");
    setResult(null);

    try {
      const verification = await requestApi("/check", {
        method: "POST",

        headers: {
          "Content-Type": "application/json"
        },

        body: JSON.stringify({
          message: text,
          district: center.profile.district
        })
      });

      setResult(verification);

      if (username) setHistoryVersion(version => version + 1);
    } catch (error) {
      setError(error.message);
    } finally {
      setChecking(false);
    }
  }


  

  function renderPage() {
    if (selectedAlert) {
      return (
        <AlertDetail
          alert={selectedAlert}
          onBack={() => setSelectedAlert(null)}
        />
      );
    }

    if (page === "home") {
      return (
        <HomePage
          query={query}
          setQuery={setQuery}
          filteredAlerts={filteredAlerts}
          category={category}
          setCategory={setCategory}
          weather={center}
          onNavigate={navigate}
          onSelectAlert={selectAlert}
        />
      );
    }

    if (page === "check") {
      return (
        <CheckPage
          message={message}
          setMessage={value => {
            setMessage(value);
            setResult(null);
          }}
          checking={checking}
          result={result}
          onVerify={verifyMessage}
          onSelectAlert={selectAlert}
        />
      );
    }

    if (page === "history") {
      if (!username) return (
        <section className="account-page history-gate">
          <h1 className="page-title">História kontrol</h1>
          <p className="page-sub">Prihláste sa a zobrazte si uložené kontroly.</p>
          <div className="home-actions">
            <button className="primary" onClick={() => navigate("login")}>Prihlásiť sa</button>
            <button className="secondary-button" onClick={() => navigate("register")}>Vytvoriť účet</button>
          </div>
        </section>
      );
      if (historyLoading) return <p className="empty" role="status">Načítavam históriu…</p>;
      return (
        <HistoryPage
          history={history}
          onNavigate={navigate}
        />
      );
    }

    if (page === "weather") return <WeatherPage center={center} />;

    if ((page === "login" || page === "register") && !username) {
      return <AccountForm key={page} mode={page} onAccount={changeAccount} onNavigate={navigate} checking={checking} />;
    }

    return <LocalProfile center={center} accountForm={
      <ProfileAccount username={username} onAccount={changeAccount} onNavigate={navigate} checking={checking} />
    } />;
  }


  function renderNavigation() {
    return navigation.map(({ key, label, Icon }) => (
      <button key={key} className={page === key ? "active" : ""}
        aria-current={page === key ? "page" : undefined} onClick={() => navigate(key)}>
        <Icon size={18} aria-hidden="true" />
        <span>{label}</span>
        {key === "weather" && center.profile.showUnread && center.unread > 0 && (
          <span className="warning-badge" aria-label={`Neprečítané: ${center.unread}`}>{center.unread}</span>
        )}
      </button>
    ));
  }

  return (
    <div className="app">
      <header className="site-header">
        <div className="site-header-inner">
          <button className="site-brand" aria-label="CrisisCheck domov" onClick={() => navigate("home")}>
            <ShieldCheck size={23} aria-hidden="true" />
            <span>CrisisCheck</span>
          </button>
          <nav className="site-nav" aria-label="Hlavná navigácia">{renderNavigation()}</nav>
          {username ? (
            <button className="secondary-button account-link" onClick={() => navigate("profile")} aria-label="Otvoriť profil">
              <UserRound size={17} aria-hidden="true" />
              <span>{center.profile.name || username}</span>
            </button>
          ) : (
            <button className="secondary-button account-link" onClick={() => navigate("login")}>Prihlásiť sa</button>
          )}
        </div>
      </header>
      <main className="main">
        <div className="content">
          {error && (
            <div className="error">
              <AlertTriangle size={18} />

              <span>{error}</span>

              <button
                onClick={() => setError("")}
                aria-label="Zavrieť upozornenie"
              >
                ×
              </button>
            </div>
          )}

          {loading ? (
            <div className="empty">
              Načítavam údaje...
            </div>
          ) : (
            renderPage()
          )}
        </div>
      </main>


      

      <nav className="bottom-nav" aria-label="Mobilná navigácia">{renderNavigation()}</nav>

    </div>
  );
}
