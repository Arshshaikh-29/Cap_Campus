import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Student Account & Sign In",
  description: "Sign in to CAP Compass with Google to access saved shortlists, AI counselling, and CAP option-form tools.",
  robots: {
    index: false,
    follow: false,
    nocache: true,
  },
};

export default function LoginLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
