import ProductSearch from "./components/product-search";

export default function Home() {
  return (
    <main>
      <section className="hero">
        <p className="eyebrow">AI-powered discovery</p>
        <h1>Find what fits your style.</h1>
        <p className="subtitle">
          Search across online retailers and nearby stores using a description or reference image.
        </p>
        <ProductSearch />
      </section>
    </main>
  );
}
