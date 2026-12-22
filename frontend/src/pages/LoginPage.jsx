import { useNavigate } from "react-router-dom";
import AuthForm from "../components/AuthForm";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();

  async function handleLogin(username, password) {
    await login(username, password);
    navigate("/", { replace: true });
  }

  return (
    <AuthForm
      title="Welcome back"
      subtitle="Sign in to your paper trading account"
      submitLabel="Sign In"
      footerText="New here?"
      footerLinkLabel="Create an account"
      footerTo="/signup"
      onSubmit={handleLogin}
    />
  );
}