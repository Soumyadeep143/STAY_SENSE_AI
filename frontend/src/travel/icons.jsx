const paths = {
  compass: <><circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5 5-2Z"/></>,
  map: <><path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3V6Z"/><path d="M9 3v15M15 6v15"/></>,
  pin: <><path d="M20 10c0 6-8 11-8 11S4 16 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/></>,
  arrow: <path d="M3 12h17m-7-7 7 7-7 7"/>,
  diagonal: <path d="M7 17 17 7M7 7h10v10"/>,
  search: <><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/></>,
  sliders: <><path d="M3 6h18M3 12h18M3 18h18"/><path d="M8 3v6M16 9v6M10 15v6"/></>,
  calendar: <><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18m-13 5h3m2 0h3"/></>,
  add: <path d="M12 5v14M5 12h14"/>, close: <path d="m6 6 12 12M18 6 6 18"/>,
  menu: <path d="M3 6h18M3 12h18M3 18h18"/>,
  info: <><circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8v.2"/></>,
  hotel: <><path d="M3 18v-7m0 3h18m0 4v-6a2 2 0 0 0-2-2h-8v4m-8 0h8"/><circle cx="7" cy="11" r="2"/></>,
  check: <path d="m5 12 4 4 10-10"/>, up: <path d="m6 14 6-6 6 6"/>, down: <path d="m6 10 6 6 6-6"/>,
  history: <><path d="M3 12a9 9 0 1 1 2.7 6.4M3 7v5h5m4-5v5l3 2"/></>,
};
export function Icon({name,size=20}) { return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>; }
