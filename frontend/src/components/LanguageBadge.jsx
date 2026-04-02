export default function LanguageBadge({ languages }) {
  return (
    <div className="tag language-tag">
      Languages: {Array.isArray(languages) ? languages.join(", ") : languages}
    </div>
  );
}
