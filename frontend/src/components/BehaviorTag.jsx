export default function BehaviorTag({ persona }) {
  return (
    <div className="tag behavior-tag">
      Persona: {persona.replace("_", " ")}
    </div>
  );
}
