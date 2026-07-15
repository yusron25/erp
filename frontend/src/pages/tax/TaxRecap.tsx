import { useState } from "react";
import {
  Card,
  Group,
  SimpleGrid,
  Text,
  Stack,
  Table,
  ScrollArea,
  Center,
  Loader,
  ThemeIcon,
} from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { IconReceiptTax, IconReceipt2, IconScale } from "@tabler/icons-react";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

function StatCard({ label, value, hint, color, icon: Icon }: any) {
  return (
    <Card withBorder radius="md" padding="lg">
      <Group justify="space-between" align="flex-start">
        <Stack gap={2}>
          <Text size="sm" c="dimmed" fw={600}>{label}</Text>
          <Text fz={24} fw={800} c={color}>{formatIDR(value)}</Text>
          {hint && <Text size="xs" c="dimmed">{hint}</Text>}
        </Stack>
        <ThemeIcon size={42} radius="md" variant="light" color={color}><Icon size={22} /></ThemeIcon>
      </Group>
    </Card>
  );
}

export default function TaxRecap() {
  const [from, setFrom] = useState<Date | null>(null);
  const [to, setTo] = useState<Date | null>(null);
  const params = {
    date_from: from ? dayjs(from).format("YYYY-MM-DD") : undefined,
    date_to: to ? dayjs(to).format("YYYY-MM-DD") : undefined,
  };

  const ppn = useQuery({ queryKey: ["tax-recap", "ppn", params], queryFn: async () => (await api.get("/tax/reports/ppn-recap/", { params })).data });
  const pph = useQuery({ queryKey: ["tax-recap", "pph", params], queryFn: async () => (await api.get("/tax/reports/pph-recap/", { params })).data });

  const kurang = Number(ppn.data?.kurang_bayar ?? 0);

  return (
    <Stack>
      <Group>
        <DateInput placeholder="Dari tanggal" valueFormat="DD/MM/YYYY" clearable value={from} onChange={setFrom} />
        <DateInput placeholder="Sampai tanggal" valueFormat="DD/MM/YYYY" clearable value={to} onChange={setTo} />
      </Group>

      <Text fw={700} size="sm" c="dimmed" tt="uppercase">SPT Masa PPN</Text>
      {ppn.isLoading || !ppn.data ? (
        <Center p="md"><Loader size="sm" /></Center>
      ) : (
        <SimpleGrid cols={{ base: 1, md: 3 }}>
          <StatCard label="PPN Keluaran" value={ppn.data.ppn_keluaran} hint={`${ppn.data.count_keluaran} faktur`} color="indigo" icon={IconReceiptTax} />
          <StatCard label="PPN Masukan" value={ppn.data.ppn_masukan} hint={`${ppn.data.count_masukan} faktur`} color="teal" icon={IconReceipt2} />
          <StatCard
            label={kurang >= 0 ? "PPN Kurang Bayar" : "PPN Lebih Bayar"}
            value={Math.abs(kurang)}
            hint="Keluaran − Masukan"
            color={kurang >= 0 ? "red" : "green"}
            icon={IconScale}
          />
        </SimpleGrid>
      )}

      <Text fw={700} size="sm" c="dimmed" tt="uppercase" mt="md">Rekap PPh (Bukti Potong)</Text>
      <Card withBorder padding={0} radius="md">
        {pph.isLoading || !pph.data ? (
          <Center p="md"><Loader size="sm" /></Center>
        ) : pph.data.rows.length === 0 ? (
          <Center p="md"><Text c="dimmed" size="sm">Belum ada bukti potong.</Text></Center>
        ) : (
          <ScrollArea>
            <Table striped verticalSpacing="sm" miw={420}>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Jenis PPh</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Total DPP</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Total PPh</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {pph.data.rows.map((r: any) => (
                  <Table.Tr key={r.pph_type}>
                    <Table.Td>{r.label}</Table.Td>
                    <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.base)}</Table.Td>
                    <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.amount)}</Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
              <Table.Tfoot>
                <Table.Tr style={{ fontWeight: 700 }}>
                  <Table.Td>Total</Table.Td>
                  <Table.Td />
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(pph.data.total)}</Table.Td>
                </Table.Tr>
              </Table.Tfoot>
            </Table>
          </ScrollArea>
        )}
      </Card>
    </Stack>
  );
}
