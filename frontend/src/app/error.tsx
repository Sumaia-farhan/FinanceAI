"use client";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <main className="mx-auto max-w-md space-y-4 px-6 py-16">
      <h1 className="text-2xl font-semibold">This page could not load</h1>
      <button className="underline" onClick={reset}>Try again</button>
    </main>
  );
}
