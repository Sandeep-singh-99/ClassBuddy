import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

export function DocumentQASourceListSkeleton({ count = 3 }: { count?: number }) {
  return (
    <div role="status" aria-label="Loading documents" className="space-y-4">
      <span className="sr-only">Loading documents…</span>
      {Array.from({ length: count }).map((_, index) => (
        <div
          key={index}
          className="space-y-2.5 rounded-xl border border-border bg-background p-3"
        >
          <div className="flex items-start gap-2.5">
            <Skeleton className="mt-0.5 h-4 w-4 shrink-0 rounded-sm" />
            <div className="flex-1 space-y-1.5">
              <Skeleton className="h-4 w-4/5" />
              <Skeleton className="h-3.5 w-1/2" />
            </div>
          </div>
          <div className="flex items-center gap-1.5">
            <Skeleton className="h-3.5 w-3.5 rounded-full" />
            <Skeleton className="h-3 w-24" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function DocumentQAAnswerSkeleton() {
  return (
    <div className="space-y-5 pt-2" aria-hidden="true">
      <div className="space-y-2.5">
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-11/12" />
        <Skeleton className="h-4 w-4/5" />
      </div>
      <div className="grid gap-3 xl:grid-cols-2">
        <div className="space-y-2.5 rounded-xl border border-border bg-muted/30 p-4">
          <div className="flex items-start justify-between gap-3">
            <div className="flex-1 space-y-1.5">
              <Skeleton className="h-4 w-3/4" />
              <Skeleton className="h-3 w-16" />
            </div>
            <Skeleton className="h-4 w-4 shrink-0" />
          </div>
          <Skeleton className="h-3 w-full" />
          <Skeleton className="h-3 w-5/6" />
        </div>
        <div className="space-y-2.5 rounded-xl border border-border bg-muted/30 p-4">
          <div className="flex items-start justify-between gap-3">
            <div className="flex-1 space-y-1.5">
              <Skeleton className="h-4 w-2/3" />
              <Skeleton className="h-3 w-16" />
            </div>
            <Skeleton className="h-4 w-4 shrink-0" />
          </div>
          <Skeleton className="h-3 w-full" />
          <Skeleton className="h-3 w-4/5" />
        </div>
      </div>
    </div>
  );
}

export default function DocumentQASkeleton({
  includeHeader = false,
}: {
  includeHeader?: boolean;
}) {
  const body = (
    <div
      role="status"
      aria-label="Loading document Q&A"
      className="grid items-start gap-6 lg:grid-cols-[280px_minmax(0,1fr)] xl:grid-cols-[310px_minmax(0,1fr)]"
    >
      <span className="sr-only">Loading your classrooms…</span>

      <aside className="min-w-0 space-y-4">
        <Card className="gap-5 p-5">
          <div className="space-y-2">
            <Skeleton className="h-4 w-20" />
            <Skeleton className="h-11 w-full rounded-md" />
          </div>
          <div className="flex items-center justify-between gap-2 border-t border-border pt-4">
            <div className="flex items-center gap-2">
              <Skeleton className="h-4 w-4 rounded-sm" />
              <Skeleton className="h-4 w-24" />
            </div>
            <Skeleton className="h-11 w-11 rounded-md" />
          </div>
          <DocumentQASourceListSkeleton count={3} />
        </Card>
        <div className="flex items-center gap-2 px-1">
          <Skeleton className="h-4 w-4 shrink-0 rounded-sm" />
          <Skeleton className="h-3.5 w-52" />
        </div>
      </aside>

      <section className="min-w-0 space-y-5">
        <Card className="gap-5 p-5 sm:p-7">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Skeleton className="h-5 w-5 rounded-sm" />
              <Skeleton className="h-5 w-32" />
            </div>
            <Skeleton className="h-6 w-28 rounded-full" />
          </div>
          <div className="space-y-3">
            <Skeleton className="h-32 w-full rounded-xl" />
            <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
              <Skeleton className="h-4 w-64" />
              <Skeleton className="h-11 w-40 rounded-md" />
            </div>
          </div>
        </Card>

        <div className="flex flex-col items-center gap-4 rounded-2xl border border-dashed border-border px-6 py-12">
          <Skeleton className="h-14 w-14 rounded-2xl" />
          <div className="flex w-full max-w-md flex-col items-center space-y-2">
            <Skeleton className="h-5 w-64" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-4/5" />
          </div>
        </div>
      </section>
    </div>
  );

  if (!includeHeader) {
    return body;
  }

  return (
    <div className="mx-auto max-w-7xl space-y-7 p-4 sm:p-8">
      <header className="flex flex-col justify-between gap-5 border-b border-border pb-6 sm:flex-row sm:items-center">
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <Skeleton className="h-4 w-4 rounded-sm" />
            <Skeleton className="h-3.5 w-36" />
          </div>
          <Skeleton className="h-9 w-72 sm:h-10 sm:w-96" />
          <Skeleton className="h-4 w-full max-w-lg" />
        </div>
      </header>
      {body}
    </div>
  );
}
