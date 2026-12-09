export default function Home() {
  return (
    <main>
      <section className="hero">
        <p className="eyebrow">AI-powered clothing discovery</p>
        <h1>Find the clothes that fit your style.</h1>
        <p className="subtitle">
          Search across online retailers and nearby stores using a description or reference image.
        </p>
        <form className="search" aria-label="Product search">
          <input name="query" type="search" placeholder="Try “green linen shirt for hot weather”" aria-label="Describe a clothing item" />
          <button type="submit">Search</button>
        </form>
      </section>
    </main>
  );
}
