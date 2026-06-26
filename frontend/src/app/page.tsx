import { HealthStatus } from "@/components/health-status";

export default function Home() {
  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col items-center justify-center gap-10 px-6 py-16">
      <header className="flex flex-col items-center gap-3 text-center">
        <h1 className="text-3xl font-semibold tracking-tight">Chat With Your Docs</h1>
        <p className="max-w-prose text-muted-foreground">
          Grounded answers from your documents, with citations you can verify.
        </p>
      </header>

      <HealthStatus />

      <p className="text-xs text-muted-foreground">
        Milestone 0 — scaffold. Document upload and chat arrive in the next milestones.
      </p>
    </main>
  );
}
