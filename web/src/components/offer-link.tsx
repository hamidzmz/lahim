import { ExternalLink } from "lucide-react";
import type { Offer } from "@/lib/api";
import { SHOP_NAMES } from "@/lib/labels";

/**
 * Click-out to this offer's own product page on the shop's site, in a new tab. Lahim only links: buying
 * happens on the shop (no cart, no login, no proxy; L5). One component so every list of offers links the
 * same way, with `nofollow` and no referrer.
 *
 * One fixed-width button (7rem) with a short word, the same for "خرید" and "مشاهده", so a column of them lines up whatever the shop is called; the
 * shop name is in the accessible name and the tooltip. The button is blue only when buying is sensible: an
 * out-of-stock or flagged-price offer gets the neutral "مشاهده" (view) button instead, so Lahim never
 * invites a purchase it would not recommend (L2). The parent decides where it sits (`className`).
 */
export function OfferLink({ offer, className = "" }: { offer: Offer; className?: string }) {
  const shop = SHOP_NAMES[offer.shop] ?? offer.shop;
  const quiet = !offer.in_stock || !!offer.price_flag;
  const word = quiet ? "مشاهده" : "خرید";
  const name = `${word} در ${shop}، صفحهٔ محصول در سایت فروشگاه`;
  return (
    <a
      href={offer.url}
      target="_blank"
      rel="noopener noreferrer nofollow"
      aria-label={name}
      title={name}
      data-offer-link=""
      className={`${quiet ? "btn-quiet" : "btn-soft"} w-28 shrink-0 ${className}`}
    >
      {word}
      <ExternalLink className="size-3.5" aria-hidden />
    </a>
  );
}
