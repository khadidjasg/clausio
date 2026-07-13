export default function LoginPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-brand-50">
      <div className="w-full max-w-sm rounded-xl bg-white p-8 shadow-sm">
        <h1 className="mb-6 text-xl font-medium text-brand-900">Connexion a Clausio</h1>
        {/* TODO: formulaire connecte a POST /api/auth/login/ */}
      </div>
    </div>
  );
}
