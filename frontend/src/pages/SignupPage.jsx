import { useNavigate } from "react-router-dom";
import AuthForm from "../components/AuthForm";
import { useAuth } from "../context/AuthContext";

export default function SignupPage() {
  const { signup } = useAuth();
  const navigate = useNavigate();

  async function handleSignup(username, password) {
    await signup(username, password);
    navigate("/", { replace: true });
  }

  return (
    <AuthForm
      title="Create account"
      subtitle="Start with $100,000.00 in paper trading cash"
      submitLabel="Create Account"
      footerText="Already have an account?"
      footerLinkLabel="Sign in"
      footerTo="/login"
      isSignup
      onSubmit={handleSignup}
    />
  );
}