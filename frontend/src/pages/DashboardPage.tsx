import {
  SimpleGrid,
  Card,
  Group,
  Text,
  ThemeIcon,
  Stack,
  Badge,
  Skeleton,
} from "@mantine/core";
import {
  IconWallet,
  IconArrowDownRight,
  IconArrowUpRight,
  IconFileInvoice,
  IconCar,
  IconReceipt2,
} from "@tabler/icons-react";
import { useQuery } from "@tanstack/react-query";
import { PageHeader } from "../components/PageHeader";
import { useAuth } from "../lib/auth";
import { api } from "../lib/api";
import { formatIDR } from "../lib/format";

export default function DashboardPage() {
  const { user } = useAuth();
  const { data, isLoading } = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: async () => (await api.get("/dashboard/summary/")).data,
  });

  const kpis = [
    { label: "Posisi Kas & Bank", value: formatIDR(data?.cash_balance ?? 0), hint: "Saldo kas/bank berjalan", icon: IconWallet, color: "indigo" },
    { label: "Piutang (AR)", value: formatIDR(data?.ar_total ?? 0), hint: "Faktur belum lunas", icon: IconArrowDownRight, color: "teal" },
    { label: "Hutang (AP)", value: formatIDR(data?.ap_total ?? 0), hint: "Tagihan belum dibayar", icon: IconArrowUpRight, color: "orange" },
    { label: "Faktur Jatuh Tempo", value: String(data?.overdue_invoices ?? 0), hint: "Lewat tanggal jatuh tempo", icon: IconFileInvoice, color: "red" },
    { label: "Dokumen Fleet", value: String(data?.fleet_docs_expiring ?? 0), hint: "Kedaluwarsa ≤ 60 hari", icon: IconCar, color: "grape" },
    { label: "PPN Bulan Ini", value: formatIDR(data?.ppn_month ?? 0), hint: "Keluaran − Masukan", icon: IconReceipt2, color: "blue" },
  ];

  return (
    <>
      <PageHeader
        title={`Halo, ${user?.first_name || user?.username} 👋`}
        subtitle="Ringkasan operasional perusahaan"
        action={<Badge size="lg" variant="dot" color="teal">Sistem aktif</Badge>}
      />

      <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }} spacing="lg">
        {kpis.map((k) => (
          <Card key={k.label} withBorder radius="md" padding="lg">
            <Group justify="space-between" align="flex-start">
              <Stack gap={2}>
                <Text size="sm" c="dimmed" fw={600}>{k.label}</Text>
                {isLoading ? (
                  <Skeleton height={30} width={140} my={4} />
                ) : (
                  <Text fz={28} fw={800} lh={1.1}>{k.value}</Text>
                )}
                <Text size="xs" c="dimmed">{k.hint}</Text>
              </Stack>
              <ThemeIcon size={46} radius="md" variant="light" color={k.color}>
                <k.icon size={24} />
              </ThemeIcon>
            </Group>
          </Card>
        ))}
      </SimpleGrid>
    </>
  );
}
