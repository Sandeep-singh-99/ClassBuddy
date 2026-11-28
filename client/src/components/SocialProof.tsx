export default function SocialProof() {
  const stats = [
    { value: "10,000+", label: "Active Students" },
    { value: "450+", label: "Classroom Groups" },
    { value: "98.4%", label: "Concept Retention" },
    { value: "2.5M+", label: "Questions Solved" },
  ];

  return (
    <section className="py-14 border-y border-black/[0.08] dark:border-white/[0.08] bg-muted/20">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* 4 Precision Stats in Clean Editorial Grid */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-6">
          {stats.map((item, idx) => (
            <div key={idx} className="text-left space-y-1">
              <div className="text-2xl sm:text-3xl font-bold tracking-tight text-foreground font-mono">
                {item.value}
              </div>
              <div className="text-xs font-semibold text-foreground">
                {item.label}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
