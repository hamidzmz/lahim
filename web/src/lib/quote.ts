/**
 * What N pieces really cost at one offer: pack size, minimum order, quantity price breaks and stock.
 * Mirrors `offer_cost` in partscan/bom/optimize.py so the part page and the BOM plan agree.
 */

import type { Offer } from "./api";

export interface Quote {
  offer: Offer;
  units: number; // listings bought (packs when pack_qty > 1)
  pieces: number;
  unitPrice: number; // per piece actually paid
  total: number;
  extra: number; // pieces beyond what was asked
  breakAt: number | null; // quantity break that applied
}

export function quote(offer: Offer, need: number): Quote | null {
  if (!offer.in_stock || offer.price_flag || !offer.price_toman) return null;
  const pack = Math.max(1, offer.pack_qty || 1);
  const minUnits = Math.max(1, offer.min_qty || 1);
  const units = Math.max(Math.ceil(need / pack), minUnits);
  const pieces = units * pack;
  if (offer.stock_qty != null && offer.stock_qty < units) return null;
  let perPiece = pack > 1 ? offer.price_toman / pack : offer.unit_price_toman ?? offer.price_toman;
  let breakAt: number | null = null;
  if (pack === 1) {
    for (const b of [...offer.price_breaks].sort((a, c) => a.min_qty - c.min_qty)) {
      if (pieces >= b.min_qty && b.unit_price_toman < perPiece) {
        perPiece = b.unit_price_toman;
        breakAt = b.min_qty;
      }
    }
  }
  return {
    offer,
    units,
    pieces,
    unitPrice: Math.round(perPiece),
    total: Math.round(perPiece * pieces),
    extra: pieces - need,
    breakAt,
  };
}

export function quotes(offers: Offer[], need: number): Quote[] {
  return offers
    .map((o) => quote(o, need))
    .filter((q): q is Quote => q !== null)
    .sort((a, b) => a.total - b.total);
}
