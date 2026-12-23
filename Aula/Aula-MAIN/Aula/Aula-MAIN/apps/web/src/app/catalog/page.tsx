"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowRight, BookOpen, Loader2, Search, Sparkles, UserRound } from "lucide-react";
import { PageHeader } from "@/components/ui/page-header";
import { EmptyState } from "@/components/ui/empty-state";
import { getCatalog } from "@/lib/api/commerce";
import type { CatalogItem } from "@/lib/types";
import { formatMoney } from "@/lib/utils";

export default function CatalogPage() {
  const [items, setItems] = useState<CatalogItem[]>([]);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    getCatalog()
      .then((data) => { if (active) setItems(data); })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load the catalog.");
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  const categories = useMemo(
    () => Array.from(new Set(items.map((item) => item.category))).sort(),
    [items],
  );
  const visible = items.filter((item) => {
    const matchesQuery = `${item.title} ${item.summary} ${item.instructor}`
      .toLowerCase()
      .includes(query.toLowerCase());
    return matchesQuery && (category === "all" || item.category === category);
  });

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Public catalog"
        title="Learn something new"
        description="Browse published courses from Aula workspaces and buy access instantly."
      />

      <section className="catalog-hero">
        <div>
          <h2>Courses from real workspaces, ready when you are.</h2>
          <p>Every purchase creates an enrollment and a purchase-based access grant. No workspace invite required.</p>
        </div>
        <div className="catalog-hero-stat">
          <strong>{items.length}</strong>
          <span>Published courses</span>
        </div>
      </section>

      <div className="catalog-toolbar">
        <label className="catalog-search">
          <Search size={16} />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search courses or instructors"
            aria-label="Search courses"
          />
        </label>
        <select value={category} onChange={(event) => setCategory(event.target.value)} aria-label="Filter by category">
          <option value="all">All categories</option>
          {categories.map((item) => <option key={item} value={item}>{item}</option>)}
        </select>
      </div>

      {loading ? (
        <div className="commerce-loading"><Loader2 size={16} className="animate-spin" />Loading catalog…</div>
      ) : error ? (
        <div className="commerce-error">{error}</div>
      ) : visible.length === 0 ? (
        <EmptyState
          icon={BookOpen}
          title="No courses found"
          description="Try a different search or category."
        />
      ) : (
        <div className="catalog-grid">
          {visible.map((item) => (
            <article key={item.id} className="catalog-card">
              <div className="catalog-cover">
                <span className="catalog-cover-glyph"><Sparkles size={22} /></span>
                <span className="catalog-cover-tag">{item.level}</span>
              </div>
              <div className="catalog-card-body">
                <h3>{item.title}</h3>
                <p>{item.summary}</p>
                <div className="catalog-meta">
                  <span><UserRound size={12} />{item.instructor}</span>
                  <span><BookOpen size={12} />{item.lessonCount} lessons</span>
                </div>
                <div className="catalog-card-footer">
                  <span className="commerce-price">{formatMoney(item.priceMinor, item.currency)}<small>course</small></span>
                  <Link href={`/catalog/${item.id}`} className="button button-secondary">
                    View course <ArrowRight size={14} />
                  </Link>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
