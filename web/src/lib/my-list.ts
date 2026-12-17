"use client";

import { useSyncExternalStore } from "react";

import type { Form } from "./api";

/** "My parts list": kept in this browser (localStorage), fed from part pages, optimized on /list. */
export interface ListItem {
  key: string; // part_key
  name: string;
  form: Form;
  image: string;
  qty: number;
}

const STORAGE = "lahim:list:v1";
const listeners = new Set<() => void>();
let cache: ListItem[] | null = null;
const EMPTY: ListItem[] = [];

function read(): ListItem[] {
  if (cache) return cache;
  try {
    cache = JSON.parse(localStorage.getItem(STORAGE) ?? "[]") as ListItem[];
  } catch {
    cache = [];
  }
  return cache;
}

function write(items: ListItem[]) {
  cache = items;
  try {
    localStorage.setItem(STORAGE, JSON.stringify(items));
  } catch {
    /* private mode or full storage: the list still works for this page view */
  }
  listeners.forEach((l) => l());
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  const onStorage = (e: StorageEvent) => {
    if (e.key === STORAGE) {
      cache = null;
      listener();
    }
  };
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", onStorage);
  };
}

export function useMyList(): ListItem[] {
  return useSyncExternalStore(subscribe, read, () => EMPTY);
}

export const myList = {
  add(item: Omit<ListItem, "qty">, qty = 1) {
    const items = read();
    const existing = items.find((i) => i.key === item.key);
    write(
      existing
        ? items.map((i) => (i.key === item.key ? { ...i, qty: i.qty + qty } : i))
        : [...items, { ...item, qty }],
    );
  },
  setQty(key: string, qty: number) {
    write(read().map((i) => (i.key === key ? { ...i, qty: Math.max(1, Math.min(100000, qty)) } : i)));
  },
  remove(key: string) {
    write(read().filter((i) => i.key !== key));
  },
  clear() {
    write([]);
  },
};
