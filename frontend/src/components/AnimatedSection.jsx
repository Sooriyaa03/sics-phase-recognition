// src/components/AnimatedSection.jsx
export default function AnimatedSection({ children }) {
  return (
    <div
      className="fade-up"
      style={{
        animationDuration: "0.35s",
        animationTimingFunction: "ease-out",
      }}
    >
      {children}
    </div>
  );
}
