import { notifications } from "@mantine/notifications";
import { api } from "./api";

/** Ambil PDF (dengan header auth) lalu buka di tab baru untuk dilihat/dicetak. */
export async function openPdf(url: string) {
  try {
    const res = await api.get(url, { responseType: "blob" });
    const blob = new Blob([res.data], { type: "application/pdf" });
    const objUrl = URL.createObjectURL(blob);
    window.open(objUrl, "_blank");
    setTimeout(() => URL.revokeObjectURL(objUrl), 60_000);
  } catch {
    notifications.show({ color: "red", message: "Gagal memuat PDF" });
  }
}
