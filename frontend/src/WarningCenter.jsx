import React, { useEffect, useState } from "react";
import { Bell, CloudLightning, ExternalLink, MapPin, RefreshCw, ShieldCheck, UserRound } from "lucide-react";

import { cities, districtLabel, districtsByRegion, districtValue, isKnownDistrict, matchesDistrict } from "./districts";

const REFRESH_MS = 5 * 60 * 1000;
const meteoAlarm = "https://meteoalarm.org?region=SK";

const sources = {
  "Počasie": {
    publisher: "SHMÚ",
    hint: "Porovnajte jav, okres, stupeň výstrahy a čas platnosti.",
    url: "https://www.shmu.sk/sk/?page=1&id=meteo_vystraha",
  },
  "Povodne": {
    publisher: "SHMÚ",
    hint: "Skontrolujte povodie, okres a čas platnosti hydrologickej výstrahy.",
    url: "https://www.shmu.sk/sk/?page=1&id=meteo_vystraha",
  },
  "Doprava": {
    publisher: "Slovenská správa ciest",
    hint: "Hľadajte číslo cesty, presný úsek a termín obmedzenia.",
    url: "https://www.zjazdnost.sk/situation/list.html",
  },
  "Odstávky vody na východe": {
    publisher: "Východoslovenská vodárenská spoločnosť",
    hint: "Overte obec, ulicu a predpokladaný čas obnovenia dodávky.",
    url: "https://www.vodarne.eu/zakaznicka-zona/kalendar-odstavok/havarie-a-poruchy",
  },
  "Civilná ochrana": {
    publisher: "Ministerstvo vnútra SR",
    hint: "Pri hlásení o mimoriadnej udalosti sledujte pokyny obce a civilnej ochrany.",
    url: "https://www.minv.sk/?varovanie-obyvatelstva-1=",
  },
};

export function VerificationGuide() {
  const [category, setCategory] = useState("Počasie");
  const { publisher, hint, url } = sources[category];
  return (
    <section className="verification-guide">
      <h2><ShieldCheck size={22} /> Overenie pri zdroji</h2>
      <label htmlFor="source-category">Typ udalosti</label>
      <select id="source-category" value={category} onChange={event => setCategory(event.target.value)}>
        {Object.keys(sources).map(name => <option key={name}>{name}</option>)}
      </select>
      <p>{hint} Skontrolujte aj čas zverejnenia a prípadnú aktualizáciu.</p>
      <a className="source-link" href={url} target="_blank" rel="noreferrer">
        Otvoriť zdroj: {publisher} <ExternalLink size={16} />
      </a>
    </section>
  );
}

function readLocal(key, fallback) {
  try {
    const value = localStorage.getItem(key);
    return value ? JSON.parse(value) : fallback;
  } catch {
    return fallback;
  }
}

export function useWarningCenter() {
  const [profile, setProfile] = useState(() => {
    const value = readLocal("crisischeck-profile", {});
    return {
      name: typeof value?.name === "string" ? value.name : "",
      district: typeof value?.district === "string" ? districtValue(value.district) : "",
      showUnread: value?.showUnread !== false,
    };
  });
  const [read, setRead] = useState(() => {
    const saved = readLocal("crisischeck-read", []);
    return Array.isArray(saved) ? saved : [];
  });
  const [snapshots, setSnapshots] = useState({});
  const [loading, setLoading] = useState(true);
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    let updating = false;

    async function loadScope(scope) {
      let data;
      try {
        const response = await fetch(`/api/notices?scope=${scope}`, { signal: controller.signal });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        data = await response.json();
      } catch {
        data = { fetched_at: null, warnings: [], sources: [] };
      }

      if (controller.signal.aborted) return;
      const unavailable = data.sources.every(source => source.status === "unavailable");
      setSnapshots(previous => {
        const old = previous[scope];
        const snapshot = unavailable && old?.fetched_at
          ? { ...old, sources: data.sources.length ? data.sources : old.sources }
          : { ...data, fetched_at: unavailable ? null : data.fetched_at };
        return { ...previous, [scope]: { ...snapshot, unavailable } };
      });
    }

    async function update() {
      if (updating) return;
      updating = true;
      setLoading(true);
      await Promise.all([loadScope("weather"), loadScope("local")]);
      updating = false;
      if (!controller.signal.aborted) setLoading(false);
    }
    update();
    const timer = setInterval(update, REFRESH_MS);
    return () => {
      controller.abort();
      clearInterval(timer);
    };
  }, [refresh]);

  const availableSnapshots = [snapshots.weather, snapshots.local].filter(Boolean);
  const allWarnings = availableSnapshots.flatMap(item => item.warnings);
  const sources = availableSnapshots.flatMap(item => item.sources);
  const fetchedAt = availableSnapshots.map(item => item.fetched_at).filter(Boolean).sort().at(-1);
  const snapshot = fetchedAt ? { fetched_at: fetchedAt } : null;
  const feedUnavailable = !loading && availableSnapshots.length > 0
    && availableSnapshots.every(item => item.unavailable);
  const weatherUnavailable = snapshots.weather?.unavailable;
  const staleWeather = weatherUnavailable && Boolean(snapshots.weather?.fetched_at);
  const warnings = allWarnings.filter(item => matchesDistrict(item.region, profile.district));
  const unread = warnings.filter(item => !read.includes(item.id)).length;

  function saveProfile(value) {
    localStorage.setItem("crisischeck-profile", JSON.stringify(value));
    setProfile(value);
  }

  function markRead(ids) {
    const next = [...new Set([...read, ...ids])].slice(-1500);
    try {
      localStorage.setItem("crisischeck-read", JSON.stringify(next));
    } catch {
      // The current tab still remembers read state if browser storage is unavailable.
    }
    setRead(next);
  }

  return { profile, saveProfile, read, markRead, warnings, unread, snapshot, sources, feedUnavailable, weatherUnavailable, staleWeather, loading,
    reload: () => setRefresh(value => value + 1) };
}

function timestamp(value) {
  return value ? new Date(value).toLocaleString("sk-SK", {
    dateStyle: "short", timeStyle: "short", timeZone: "Europe/Bratislava"
  }) : "Neuvedené";
}

const severityLabel = { Moderate: "Mierna", Severe: "Vážna", Extreme: "Extrémna", Minor: "Nízka" };

export function NoticeCategories({ value, onChange, district }) {
  const hasLocalNotices = matchesDistrict("Košice", district);
  if (!hasLocalNotices) {
    return <p className="attribution">Pre túto oblasť sú dostupné meteorologické výstrahy. Dopravné a vodárenské oznamy pokrývajú mesto Košice.</p>;
  }
  return (
    <div className="notice-categories" role="group" aria-label="Typ oznámenia">
      {["Všetky", "Počasie", "Doprava", "Voda"].map(category => (
        <button type="button" className="secondary-button" key={category}
          aria-pressed={value === category} onClick={() => onChange(category)}>
          {category}
        </button>
      ))}
    </div>
  );
}

export function SourceStatus({ sources }) {
  if (sources.length === 0) return null;
  return (
    <ul className="source-status" aria-label="Stav zdrojov">
      {sources.map(source => (
        <li key={source.url}>
          <a href={source.url} target="_blank" rel="noreferrer">{source.name}</a>
          {source.status === "unavailable" && <span> · nedostupný</span>}
        </li>
      ))}
    </ul>
  );
}

export function WeatherAvailability({ center }) {
  if (!center.weatherUnavailable || center.feedUnavailable) return null;
  return (
    <p className="notice" role="status">
      Meteorologické výstrahy pre Slovensko sa teraz nepodarilo načítať.
      {center.staleWeather && " Zobrazené počasie pochádza z posledného úspešného načítania."}
      {" "}<a href="https://www.shmu.sk/sk/?page=1&id=meteo_vystraha" target="_blank" rel="noreferrer">Otvoriť výstrahy SHMÚ</a>
    </p>
  );
}

export function WeatherPage({ center }) {
  const { profile, warnings, read, markRead, loading, snapshot, sources, feedUnavailable, reload } = center;
  const [category, setCategory] = useState("Všetky");
  const visible = warnings.filter(item => category === "Všetky" || item.category === category);
  const unread = visible.some(item => !read.includes(item.id));
  return (
    <>
      <div className="warning-header">
        <div><h1 className="page-title">Výstrahy</h1>
          <p>{districtLabel(profile.district)}</p></div>
        <button className="secondary-button" onClick={reload} disabled={loading}><RefreshCw size={17} /> Obnoviť</button>
      </div>
      <NoticeCategories value={category} onChange={setCategory} district={profile.district} />
      <div className="warning-toolbar">
        <span>{snapshot ? `Načítané ${timestamp(snapshot.fetched_at)}` : loading ? "Načítavam výstrahy…" : "Bez údajov"}</span>
        {unread && <button className="text-button" onClick={() => markRead(visible.map(item => item.id))}>Označiť zobrazené ako prečítané</button>}
      </div>
      {feedUnavailable && <p className="error" role="status">Zdroje sa nepodarilo načítať.
        {warnings.length > 0 && " Zobrazené údaje sú z posledného úspešného načítania."}
      </p>}
      <WeatherAvailability center={center} />
      <SourceStatus sources={sources} />
      {snapshot && !loading && !feedUnavailable && visible.length === 0 && (
        <p className="empty">Dostupné zdroje pre tento výber neuvádzajú žiadne oznámenia.</p>
      )}
      <div className="warning-grid">
        {visible.map(item => (
          <article className={read.includes(item.id) ? "warning-card" : "warning-card unread"} key={item.id}>
            <div className="warning-meta"><MapPin size={15} />{item.place || item.region} · {item.category}
              {severityLabel[item.severity] && <span className={`warning-severity ${item.severity.toLowerCase()}`}>{severityLabel[item.severity]}</span>}
            </div>
            <h2>{item.title}</h2>
            {item.category !== "Počasie" && <p className="warning-description">{item.description}</p>}
            {(item.starts_at || item.expires_at) && (
              <dl><div><dt>Začiatok</dt><dd>{timestamp(item.starts_at)}</dd></div><div><dt>Platí do</dt><dd>{timestamp(item.expires_at)}</dd></div></dl>
            )}
            <div className="warning-footer">
              <a className="source-link" href={item.source_url} target="_blank" rel="noreferrer" onClick={() => markRead([item.id])}>{item.source_name} <ExternalLink size={14} /></a>
              {!read.includes(item.id) && <button className="text-button" onClick={() => markRead([item.id])}>Označiť ako prečítané</button>}
            </div>
          </article>
        ))}
      </div>
      <p className="attribution">Údaje poskytuje <a href={meteoAlarm} target="_blank" rel="noreferrer">MeteoAlarm · EUMETNET</a> (<a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC BY 4.0</a>). CrisisCheck zobrazuje vybrané polia, prekladá označenie závažnosti a čas uvádza pre Slovensko.</p>
      <VerificationGuide />
    </>
  );
}

export function LocalProfile({ center, accountForm }) {
  const { profile, saveProfile } = center;
  const [feedback, setFeedback] = useState("");

  function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const settings = {
      name: form.get("name").trim(),
      district: form.get("district").trim(),
      showUnread: form.has("showUnread"),
    };
    try {
      saveProfile(settings);
      setFeedback("Profil bol uložený.");
    } catch {
      setFeedback("Prehliadač neumožnil uložiť profil.");
    }
  }

  return (
    <>
      <h1 className="page-title">Profil</h1>
      {accountForm}
      <div className="profile-layout">
        <section className="profile-panel">
          <h2><UserRound size={22} /> Osobné nastavenia</h2>
          <form onSubmit={submit} className="profile-form" onChange={() => setFeedback("")}>
            <label htmlFor="profile-name">Zobrazované meno</label>
            <input id="profile-name" name="name" maxLength={50} defaultValue={profile.name} />
            <label htmlFor="profile-district">Sledovaný okres</label>
            <select id="profile-district" name="district" defaultValue={profile.district}>
              <option value="">Celé Slovensko</option>
              <optgroup label="Celé mesto">
                {cities.map(city => <option key={city} value={city}>{districtLabel(city)}</option>)}
              </optgroup>
              {!isKnownDistrict(profile.district) && (
                <option>{profile.district}</option>
              )}
              {Object.entries(districtsByRegion).map(([region, districts]) => (
                <optgroup key={region} label={region}>
                  {districts.map(district => <option key={district}>{district}</option>)}
                </optgroup>
              ))}
            </select>
            <label className="checkbox-option"><input type="checkbox" name="showUnread" defaultChecked={profile.showUnread} /><Bell size={17} /> Zobrazovať počet neprečítaných výstrah</label>
            <div className="profile-submit"><button className="primary" type="submit">Uložiť profil</button><span role="status">{feedback}</span></div>
          </form>
          <p className="attribution">Nastavenia platia v tomto prehliadači.</p>
        </section>
        <section className="profile-panel">
          <h2><CloudLightning size={22} /> Zdroje údajov</h2>
          <p>Oznámenia sa obnovujú každých 5 minút. Pre Košice sú dostupné aj mestské dopravné obmedzenia a hlásenia VVS.</p>
          <a className="source-link" href={meteoAlarm} target="_blank" rel="noreferrer">MeteoAlarm <ExternalLink size={15} /></a>
        </section>
      </div>
    </>
  );
}
