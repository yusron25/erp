import { useState } from "react";
import {
  Card, Group, Select, Button, Text, Stack, Alert, Badge, SimpleGrid, Divider, Loader, Center,
} from "@mantine/core";
import { IconDownload, IconAlertTriangle, IconFileSpreadsheet, IconVaccine } from "@tabler/icons-react";
import { notifications } from "@mantine/notifications";
import { useQuery } from "@tanstack/react-query";
import { PageHeader } from "../../components/PageHeader";
import { api } from "../../lib/api";

const MONTHS = [
  "Januari", "Februari", "Maret", "April", "Mei", "Juni",
  "Juli", "Agustus", "September", "Oktober", "November", "Desember",
];
const now = new Date();
const YEARS = [0, 1, 2, 3].map((d) => String(now.getFullYear() - d));

async function download(report: string, ext: string, year: string, month: string) {
  try {
    const res = await api.get("/bpom/download/", {
      params: { report, ext, year, month },
      responseType: "blob",
    });
    const url = URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement("a");
    const prefix = report === "penyaluran" ? "PY" : "PM";
    a.href = url;
    a.download = `${year} ${MONTHS[Number(month) - 1].toUpperCase()} ${prefix} - OOT.${ext}`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 30_000);
  } catch {
    notifications.show({ color: "red", message: "Gagal mengunduh laporan" });
  }
}

function ReportCard({
  title, icon, count, report, year, month,
}: { title: string; icon: React.ReactNode; count: number; report: string; year: string; month: string }) {
  return (
    <Card withBorder radius="md" padding="lg">
      <Group justify="space-between" mb="xs">
        <Group gap="xs">{icon}<Text fw={700}>{title}</Text></Group>
        <Badge variant="light" size="lg" color={count ? "teal" : "gray"}>{count} baris</Badge>
      </Group>
      <Text size="sm" c="dimmed" mb="md">
        {report === "penyaluran"
          ? "Penyaluran/penggunaan obat OOT ke pelanggan (dari faktur penjualan terposting)."
          : "Pemasukan/penerimaan obat OOT dari pemasok (dari tagihan pembelian terposting)."}
      </Text>
      <Group>
        <Button leftSection={<IconDownload size={16} />} onClick={() => download(report, "xlsx", year, month)} disabled={!count}>
          .xlsx
        </Button>
        <Button variant="light" leftSection={<IconDownload size={16} />} onClick={() => download(report, "xls", year, month)} disabled={!count}>
          .xls
        </Button>
      </Group>
    </Card>
  );
}

export default function BpomReportPage() {
  const [year, setYear] = useState(String(now.getFullYear()));
  const [month, setMonth] = useState(String(now.getMonth() + 1));

  const { data, isLoading } = useQuery({
    queryKey: ["bpom-preview", year, month],
    queryFn: async () => (await api.get("/bpom/preview/", { params: { year, month } })).data,
  });

  return (
    <>
      <PageHeader title="Laporan BPOM (OOT)" subtitle="Laporan Obat-Obat Tertentu — Pemasukan & Penyaluran bulanan" />
      <Card withBorder radius="md" padding="lg" mb="lg">
        <Group>
          <Select label="Tahun" data={YEARS} value={year} onChange={(v) => setYear(v ?? YEARS[0])} w={120} />
          <Select label="Bulan" data={MONTHS.map((m, i) => ({ value: String(i + 1), label: m }))} value={month} onChange={(v) => setMonth(v ?? "1")} w={160} />
        </Group>
      </Card>

      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : (
        <Stack>
          {(data?.warnings ?? []).length > 0 && (
            <Alert icon={<IconAlertTriangle size={16} />} color="orange" title="Data belum lengkap">
              <Stack gap={2}>
                {data.warnings.map((w: string, i: number) => <Text size="sm" key={i}>• {w}</Text>)}
                <Text size="xs" c="dimmed" mt={4}>
                  Lengkapi Kode Obat Jadi (di master Produk), Kota/Kab mitra, dan batch/ED pada baris terkait agar laporan valid.
                </Text>
              </Stack>
            </Alert>
          )}
          <SimpleGrid cols={{ base: 1, md: 2 }}>
            <ReportCard title="Pemasukan (PM)" icon={<IconFileSpreadsheet size={18} />} count={data?.pemasukan_count ?? 0} report="pemasukan" year={year} month={month} />
            <ReportCard title="Penyaluran (PY)" icon={<IconVaccine size={18} />} count={data?.penyaluran_count ?? 0} report="penyaluran" year={year} month={month} />
          </SimpleGrid>
          <Divider />
          <Text size="xs" c="dimmed">
            File mengikuti template unggah BPOM (sheet Pemasukan/Penggunaan + KotaKab), tanggal sebagai serial Excel.
            Hanya produk bertanda <b>OOT</b> yang disertakan. Pilih .xlsx atau .xls sesuai yang diterima portal BPOM.
          </Text>
        </Stack>
      )}
    </>
  );
}
