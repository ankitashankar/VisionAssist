import { useEffect, useMemo, useRef, useState } from "react";
import {
  Accessibility, AudioLines, Camera, Check, ChevronRight, CircleHelp,
  Clock3, Eye, EyeOff, History, Home, Languages, Mic, Moon, Pause,
  Play, Repeat2, Settings, ShieldCheck, Sun, Volume2, VolumeX, X
} from "lucide-react";

type Detection = { id: number; name: string; position: "Left" | "Centre" | "Right"; confidence: number; time: string };
type Page = "home" | "history" | "settings";

const demoItems: Omit<Detection, "id" | "time">[] = [
  { name: "Person", position: "Centre", confidence: 96 },
  { name: "Bottle", position: "Left", confidence: 91 },
  { name: "Chair", position: "Right", confidence: 88 }
];

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export default function App() {
  const [page, setPage] = useState<Page>("home");
  const [demo, setDemo] = useState(true);
  const [cameraOn, setCameraOn] = useState(false);
  const [muted, setMuted] = useState(false);
  const [largeText, setLargeText] = useState(false);
  const [highContrast, setHighContrast] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);
  const [rate, setRate] = useState(1);
  const [language, setLanguage] = useState("en-IN");
  const [announcement, setAnnouncement] = useState("Welcome to VisionAssist. Demo mode is active.");
  const [history, setHistory] = useState<Detection[]>([]);
  const [cameraError, setCameraError] = useState("");
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const detections = useMemo(() => demo ? demoItems.map((item, i) => ({
    ...item, id: i + 1, time: "Demo"
  })) : [], [demo]);

  useEffect(() => {
    document.documentElement.classList.toggle("large-text", largeText);
    document.documentElement.classList.toggle("high-contrast", highContrast);
    document.documentElement.classList.toggle("reduce-motion", reducedMotion);
  }, [largeText, highContrast, reducedMotion]);

  useEffect(() => () => {
    streamRef.current?.getTracks().forEach(track => track.stop());
  }, []);

  async function toggleCamera() {
    if (cameraOn) {
      streamRef.current?.getTracks().forEach(track => track.stop());
      streamRef.current = null;
      setCameraOn(false);
      setAnnouncement("Camera preview stopped.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      streamRef.current = stream;
      if (videoRef.current) videoRef.current.srcObject = stream;
      setCameraOn(true);
      setCameraError("");
      setAnnouncement(demo
        ? "Camera preview started. The object cards are sample detections, not live AI results."
        : "Camera preview started. Connect the Python detection backend to receive live results.");
    } catch {
      setCameraError("Camera access was blocked or no camera was found. Allow camera permission in your browser.");
      setAnnouncement("Camera could not be started.");
    }
  }

  function speak(text = announcement) {
    if (muted) return;
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = rate;
      utterance.lang = language;
      window.speechSynthesis.speak(utterance);
    } else {
      setAnnouncement("Speech synthesis is not supported in this browser.");
    }
  }

  function announceDetection(item: Omit<Detection, "id" | "time">) {
    const message = `${item.name} detected on the ${item.position.toLowerCase()}.`;
    setAnnouncement(message);
    speak(message);
    setHistory(old => [{ ...item, id: Date.now(), time: new Date().toLocaleTimeString() }, ...old].slice(0, 30));
  }

  function repeatLast() { speak(); }

  const nav = [
    { id: "home" as Page, label: "Home", icon: Home },
    { id: "history" as Page, label: "History", icon: History },
    { id: "settings" as Page, label: "Settings", icon: Settings }
  ];

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">Skip to main content</a>
      <header className="topbar">
        <a className="brand" href="#" onClick={e => { e.preventDefault(); setPage("home"); }} aria-label="VisionAssist home">
          <span className="brand-mark"><Eye size={23} aria-hidden="true" /></span>
          <span>VisionAssist</span>
        </a>
        <div className="topbar-right">
          <span className={demo ? "status-pill demo-status" : "status-pill"}><span className="status-dot" />{demo ? "Demo mode" : "Backend not connected"}</span>
          <button className="icon-button" onClick={() => setPage("settings")} aria-label="Open accessibility settings"><Accessibility /></button>
        </div>
      </header>

      <div className="layout">
        <aside className="sidebar" aria-label="Main navigation">
          <p className="nav-caption">WORKSPACE</p>
          {nav.map(item => {
            const Icon = item.icon;
            return <button key={item.id} className={page === item.id ? "nav-link active" : "nav-link"} onClick={() => setPage(item.id)} aria-current={page === item.id ? "page" : undefined}>
              <Icon size={19} aria-hidden="true" /> <span>{item.label}</span><ChevronRight className="nav-chevron" size={16} />
            </button>;
          })}
          <div className="sidebar-note"><ShieldCheck size={19} /><p><strong>Designed for access</strong><br />Large controls, clear labels and audio feedback.</p></div>
        </aside>

        <main id="main-content" className="main-content">
          {page === "home" && <>
            <section className="welcome-row">
              <div><p className="eyebrow">ASSISTIVE OBJECT RECOGNITION</p><h1>Your surroundings,<br /><em>described through sound.</em></h1><p className="intro">VisionAssist identifies familiar objects and describes their approximate position with audio assistance.</p></div>
              <div className="welcome-icon" aria-hidden="true"><AudioLines size={58} /></div>
            </section>

            <section className="control-strip" aria-label="Detection controls">
              <div><span className="section-kicker">CAMERA CONTROL</span><h2>Live assistance</h2><p>Start the camera preview when you are ready.</p></div>
              <button className={cameraOn ? "primary-button stop-button" : "primary-button"} onClick={toggleCamera}>
                {cameraOn ? <Pause size={20} /> : <Play size={20} />} {cameraOn ? "Stop camera" : "Start camera"}
              </button>
            </section>

            {cameraError && <div className="alert" role="alert">{cameraError}</div>}

            <div className="content-grid">
              <section className="panel camera-panel" aria-labelledby="camera-title">
                <div className="panel-heading"><div><span className="section-kicker">CAMERA VIEW</span><h2 id="camera-title">Your live view</h2></div><span className={cameraOn ? "live-tag" : "preview-tag"}>{cameraOn ? "Camera on" : "Preview"}</span></div>
                <div className="camera-frame">
                  <video ref={videoRef} autoPlay playsInline muted aria-label="Live camera preview" />
                  {!cameraOn && <div className="camera-placeholder"><span className="camera-icon"><Camera size={34} /></span><strong>Your camera preview appears here</strong><span>Select Start camera to begin.</span></div>}
                  {cameraOn && <div className="camera-overlay-label">Camera preview only</div>}
                </div>
                <p className="camera-help"><CircleHelp size={16} /> This preview does not yet run YOLO detection. Live AI results require the Python backend connection.</p>
              </section>

              <section className="panel detections-panel" aria-labelledby="detections-title">
                <div className="panel-heading"><div><span className="section-kicker">RECOGNITION</span><h2 id="detections-title">Detected objects</h2></div><span className="count-badge">{demo ? detections.length : 0} items</span></div>
                {demo ? <div className="demo-notice" role="status">Sample data · Demo only</div> : <div className="backend-notice" role="status">Waiting for Python backend at <code>{API_BASE}</code></div>}
                <div className="detection-list">
                  {detections.map(item => <article className="detection-card" key={item.id}>
                    <span className="object-symbol" aria-hidden="true"><Eye size={20} /></span>
                    <div className="detection-info"><strong>{item.name}</strong><span>{item.position} · {item.confidence}% confidence</span></div>
                    <button className="small-audio" onClick={() => announceDetection(item)} aria-label={`Speak: ${item.name} on the ${item.position.toLowerCase()}`}><Volume2 size={19} /></button>
                  </article>)}
                  {!demo && <div className="empty-state"><Camera size={25} /><strong>No live detections yet</strong><span>Connect the Python backend to display real YOLO results here.</span></div>}
                </div>
                <button className="text-button" onClick={() => setPage("history")}>View detection history <ChevronRight size={16} /></button>
              </section>
            </div>

            <section className="audio-panel" aria-label="Audio assistance controls">
              <div className="audio-title"><span className="audio-icon"><Volume2 /></span><div><span className="section-kicker">AUDIO ASSISTANCE</span><h2>Voice feedback</h2></div></div>
              <div className="announcement-box" aria-live="polite" aria-atomic="true"><span className="announcement-label">LATEST ANNOUNCEMENT</span><p>{announcement}</p></div>
              <div className="audio-actions">
                <button className="secondary-button" onClick={() => setMuted(v => !v)} aria-pressed={muted}>{muted ? <VolumeX /> : <Volume2 />}{muted ? "Unmute" : "Mute speech"}</button>
                <button className="secondary-button" onClick={repeatLast}><Repeat2 />Repeat announcement</button>
                <label className="rate-control">Speech speed <select value={rate} onChange={e => setRate(Number(e.target.value))}><option value="0.75">Slow</option><option value="1">Normal</option><option value="1.25">Fast</option></select></label>
              </div>
            </section>

            <section className="feature-row" aria-label="Quick settings">
              <button className="feature-card" onClick={() => setPage("history")}><span className="feature-icon"><Clock3 /></span><span><strong>Detection history</strong><small>Review recent announcements</small></span><ChevronRight /></button>
              <button className="feature-card" onClick={() => setPage("settings")}><span className="feature-icon"><Accessibility /></span><span><strong>Accessibility settings</strong><small>Adjust the experience</small></span><ChevronRight /></button>
            </section>
            <section className="demo-toggle-row">
              <div><strong>Demonstration mode</strong><p>Shows sample detections so you can present the interface before backend integration.</p></div>
              <button className={demo ? "toggle on" : "toggle"} role="switch" aria-checked={demo} onClick={() => { setDemo(v => !v); setAnnouncement(demo ? "Demo mode off. Live detections are unavailable until the backend is connected." : "Demo mode on. The displayed detections are sample data."); }}><span /></button>
            </section>
          </>}

          {page === "history" && <section className="page-section"><p className="eyebrow">YOUR ACTIVITY</p><h1>Detection history</h1><p className="intro">A local list of object announcements made during this session.</p>
            {history.length ? <div className="history-list">{history.map(item => <article className="history-item" key={item.id}><span className="history-symbol"><History /></span><div><strong>{item.name}</strong><span>{item.position} · {item.time}</span></div><button className="small-audio" onClick={() => speak(`${item.name} detected on the ${item.position.toLowerCase()}`)} aria-label={`Repeat ${item.name} announcement`}><Volume2 /></button></article>)}</div> : <div className="empty-state history-empty"><History size={32} /><strong>No announcements yet</strong><span>When you use the sample detection cards, announcements will appear here.</span><button className="secondary-button" onClick={() => setPage("home")}>Go to dashboard</button></div>}
          </section>}

          {page === "settings" && <section className="page-section"><p className="eyebrow">MAKE IT COMFORTABLE</p><h1>Accessibility settings</h1><p className="intro">Adjust the interface and audio feedback to your needs.</p>
            <div className="settings-list">
              <Setting icon={<Accessibility />} title="Large text" description="Increase text size throughout the website." checked={largeText} onChange={setLargeText} />
              <Setting icon={<Eye />} title="High contrast" description="Strengthen text and surface contrast." checked={highContrast} onChange={setHighContrast} />
              <Setting icon={<Moon />} title="Reduce motion" description="Minimise non-essential interface animation." checked={reducedMotion} onChange={setReducedMotion} />
              <div className="setting-row"><span className="setting-icon"><Languages /></span><div className="setting-copy"><strong>Speech language</strong><p>Choose the language for browser speech output.</p></div><select value={language} onChange={e => setLanguage(e.target.value)} aria-label="Speech language"><option value="en-IN">English (India)</option><option value="hi-IN">Hindi</option></select></div>
              <div className="setting-row"><span className="setting-icon"><AudioLines /></span><div className="setting-copy"><strong>Speech speed</strong><p>Current speed: {rate}×</p></div><input aria-label="Speech speed" type="range" min="0.75" max="1.5" step="0.25" value={rate} onChange={e => setRate(Number(e.target.value))} /></div>
            </div>
            <button className="primary-button settings-test" onClick={() => { setAnnouncement("This is a VisionAssist accessibility speech test."); speak("This is a VisionAssist accessibility speech test."); }}><Volume2 />Test voice output</button>
          </section>}
        </main>
      </div>

      <nav className="mobile-nav" aria-label="Mobile navigation">
        {nav.map(item => { const Icon = item.icon; return <button key={item.id} onClick={() => setPage(item.id)} aria-current={page === item.id ? "page" : undefined}><Icon /><span>{item.label}</span></button>; })}
      </nav>
      <footer className="footer"><span>VisionAssist</span><span>Assistive awareness prototype · Not a mobility-aid replacement</span></footer>
    </div>
  );
}

function Setting({ icon, title, description, checked, onChange }: { icon: React.ReactNode; title: string; description: string; checked: boolean; onChange: (value: boolean) => void }) {
  return <div className="setting-row"><span className="setting-icon">{icon}</span><div className="setting-copy"><strong>{title}</strong><p>{description}</p></div><button className={checked ? "toggle on" : "toggle"} role="switch" aria-checked={checked} onClick={() => onChange(!checked)} aria-label={title}><span /></button></div>;
}