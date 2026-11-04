import Link from "next/link";

export default function ConfirmationErrorPage() {
  return (
    <main className="mx-auto max-w-md space-y-4 px-6 py-16">
      <h1 className="text-2xl font-semibold">This email link could not be verified</h1>
      <p>Use the latest email link or request a new password reset link.</p>
      <Link className="underline" href="/auth/sign-in">Back to sign in</Link>
    </main>
  );
}
