import { useState } from "react";
import { ChevronDown } from "lucide-react";

interface FAQItem {
  question: string;
  answer: string;
}

const faqs: FAQItem[] = [
  {
    question: "What can ClassBuddy turn into notes?",
    answer:
      "ClassBuddy turns slides, PDFs, and lecture audio into Markdown notes, including equations and tables.",
  },
  {
    question: "Can teachers customize grading rubrics?",
    answer:
      "Yes. Teachers set weighted criteria and can override any AI-generated grade.",
  },
  {
    question: "How do I join a classroom?",
    answer:
      "Enter your teacher’s six-character code to access shared materials and assignments.",
  },
  {
    question: "How do you protect my data?",
    answer:
      "ClassBuddy protects sign-ins and isolates classroom data. Uploaded documents stay private and are excluded from public AI model training.",
  },
  {
    question: "What can I use for free?",
    answer:
      "Students can generate 15 sets of notes per month, create 30 practice quizzes, and join up to three classrooms.",
  },
];

export default function FAQSection() {
  const [openIndex, setOpenIndex] = useState<number | null>(0);

  const toggleFAQ = (index: number) => {
    setOpenIndex(openIndex === index ? null : index);
  };

  return (
    <section id="faq" className="py-24 sm:py-32 bg-background border-t border-black/[0.08] dark:border-white/[0.08]">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
        {/* Section Header */}
        <div className="text-left">
          <h2 className="text-3xl sm:text-5xl font-bold tracking-[-0.03em] text-foreground leading-[1.1]">
            Frequently asked questions
          </h2>
        </div>

        {/* Minimalist Accordion */}
        <div className="divide-y divide-black/[0.08] dark:divide-white/[0.08] border-y border-black/[0.08] dark:border-white/[0.08]">
          {faqs.map((faq, index) => {
            const isOpen = openIndex === index;
            return (
              <div key={index} className="py-5">
                <button
                  id={`faq-btn-${index}`}
                  type="button"
                  onClick={() => toggleFAQ(index)}
                  aria-expanded={isOpen}
                  aria-controls={`faq-answer-${index}`}
                  className="w-full flex items-center justify-between text-left cursor-pointer focus:outline-none group"
                >
                  <span
                    className={`text-sm sm:text-base font-semibold transition-colors pr-6 ${
                      isOpen ? "text-primary" : "text-foreground group-hover:text-primary"
                    }`}
                  >
                    {faq.question}
                  </span>
                  <ChevronDown
                    className={`w-4 h-4 text-muted-foreground shrink-0 transition-transform duration-200 ${
                      isOpen ? "rotate-180 text-primary" : ""
                    }`}
                  />
                </button>

                {isOpen && (
                  <div
                    id={`faq-answer-${index}`}
                    role="region"
                    aria-labelledby={`faq-btn-${index}`}
                    className="pt-3 text-xs sm:text-sm text-muted-foreground leading-relaxed animate-in fade-in duration-150"
                  >
                    {faq.answer}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
