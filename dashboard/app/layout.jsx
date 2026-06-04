import "./globals.css";

export const metadata = {
  title: "Food price inflation incidence | PolicyEngine",
  description:
    "Interactive analysis of the distributional incidence of UK food-price inflation on PolicyEngine UK: +3/5/10% food-price shock scenarios, decile incidence, and a cost-of-living-payment offset as an alternative to a price cap.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
