import { redirect } from "next/navigation";

/** The BOM tool now lives in /list (paste tab). Keep old links working. */
export default function BomPage() {
  redirect("/list?mode=paste");
}
