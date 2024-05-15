import "./globals.css";
import { cn } from "@/lib/utils";
import { firsNeue, firsText } from "@/styles/fonts";

const defaultUrl = process.env.VERCEL_URL
  ? `https://${process.env.VERCEL_URL}`
  : "http://localhost:3000";

export const metadata = {
  metadataBase: new URL(defaultUrl),
  title: "Fin-sight",
  description: "Дансны хуулганы анализ",
};


export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={cn('"font-sans antialiased text-foreground"', firsNeue.variable, firsText.variable)}>
        <main className="min-h-screen flex items-center justify-center bg-[url('/background.webp')] bg-cover">
          {children}
        </main>
      </body>
    </html>
  );
}
