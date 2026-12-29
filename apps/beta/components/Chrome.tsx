"use client";
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { ArrowUpRight, Check, Mail, Menu, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAttention } from "@/lib/attention";

function Brand() {
  return <Link href="/" className="brand" aria-label="Heatwave home">
    <svg width="38" height="36" viewBox="0 0 38 36" strokeLinecap="round" strokeWidth="5.5" fill="none" aria-hidden>
      <path stroke="#ffae4b" d="M4 25C0 19 13 12 9 6"/>
      <path stroke="#ff783e" d="M14 31C8 22 28 12 22 4"/>
      <path stroke="#ff4a4a" d="M27 30C23 24 36 17 32 11"/>
    </svg>Heatwave
  </Link>;
}

function Waitlist({close}: {close: () => void}) {
  const [status, setStatus] = useState<"idle" | "submitting" | "success">("idle");
  const [error, setError] = useState("");
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const box = dialog.current!;
    box.showModal();
    return () => box.close();
  }, []);
  async function join(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (status === "submitting") return;
    const form = new FormData(event.currentTarget);
    setStatus("submitting");
    setError("");
    try {
      const res = await fetch("/api/waitlist", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({email: form.get("email"), website: form.get("website"), consent: form.has("consent")}),
        signal: AbortSignal.timeout(12000),
      });
      if (res.ok && (await res.json()).ok === true) { setStatus("success"); return; }
      setError(res.status === 429 ? "Too many attempts. Please try again later." :
        res.status === 400 ? "Please check your email address and consent." : "Couldn’t save your request. Please try again.");
    } catch { setError("Couldn’t reach Heatwave. Check your connection and try again."); }
    setStatus("idle");
  }
  return <dialog ref={dialog} aria-labelledby="waitlist-title" onCancel={close}
    onClick={e => { if (e.target === dialog.current) close(); }}>
    <div className="join-form">
      <button className="icon-btn dismiss" type="button" aria-label="Close" onClick={close}><X size={20}/></button>
      {status === "success" ? <>
        <Check size={34} className="up"/>
        <h2 id="waitlist-title">You’re on the list.</h2>
        <p>We’ve saved your request for the next beta. You can practice in the public demo now.</p>
        <Link className="action" href="/markets" onClick={close}>Explore markets <ArrowUpRight size={17}/></Link>
      </> : <>
        <Mail className="accent" size={28}/>
        <h2 id="waitlist-title">Join the waitlist</h2>
        <p>Practice is open to everyone. Get an invitation when the next Heatwave beta opens.</p>
        <form onSubmit={join}>
          <label htmlFor="signup-email">Email address</label>
          <input required autoComplete="email" placeholder="you@example.com" name="email" type="email" maxLength={254} id="signup-email"/>
          <input hidden name="website" autoComplete="off" tabIndex={-1} aria-hidden/>
          <label className="check-row"><input type="checkbox" name="consent" required/>Email me an invitation to the next Heatwave beta.</label>
          {error && <p role="alert" className="down">{error}</p>}
          <button className="action" disabled={status === "submitting"}>{status === "submitting" ? "Saving…" : "Join waitlist"} <ArrowUpRight size={17}/></button>
          <small>We store your email and the date you opt in for this invitation only.</small>
        </form>
      </>}
    </div>
  </dialog>;
}

const links = [["/trade","Paper market"], ["/creator-index", "Creator Index"], ["/social", "Social feeds"], ["/streams", "Live audiences"], ["/guide", "Guide"]];
export function Chrome({children}: {children: ReactNode}) {
  const pathname = usePathname();
  const { error, retry } = useAttention();
  const [show, setShow] = useState(false);
  const [menu, setMenu] = useState(false);
  const open = () => { setMenu(false); setShow(true); };
  return <>
    <header className="mast">
      <div className="beta-container mast-row">
        <Brand/>
        <nav id="navigation" aria-label="Main" className={menu ? "expanded" : ""}>
          {links.map(([href, title]) => <Link key={href} href={href}
            onClick={() => setMenu(false)} aria-current={pathname?.startsWith(href) ? "page" : undefined}>{title}</Link>)}
        </nav>
        <button className="nav-cta" onClick={open}>Join waitlist <ArrowUpRight size={16}/></button>
        <button className="toggle-menu icon-btn" onClick={() => setMenu(!menu)} aria-label="Menu" aria-expanded={menu} aria-controls="navigation">
          {menu ? <X size={22}/> : <Menu size={22}/>}
        </button>
      </div>
    </header>
    {error && <div className="offline" role="alert">{error} <button onClick={retry}>Retry</button></div>}
    <div className="site-body">{children}</div>
    <footer><div className="beta-container footer-row">
      <Brand/>
      <span>Practice only. No real money or wallet.</span>
      <Link href="/markets">Article practice</Link>
      <Link href="/portfolio">Portfolio</Link>
      <Link href="/replay">Replay</Link>
      <Link href="/credits">Sources & credits</Link>
      <button onClick={open}>Join waitlist ↗</button>
    </div></footer>
    {show && <Waitlist close={() => setShow(false)}/>}
  </>;
}
