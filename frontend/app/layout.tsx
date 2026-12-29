import "@fontsource-variable/manrope/index.css";
import "@fontsource-variable/newsreader/index.css";
import "./globals.css";
import "./motion.css";
import "./day2.css";
import "./day3.css";
import "./day4.css";
import "./enhancements.css";
export const metadata = { title: "PaisaGuard AI · Money overview" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
