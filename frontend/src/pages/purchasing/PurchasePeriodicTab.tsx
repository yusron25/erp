import { useState } from "react";
import {
  Card, Group, SegmentedControl, Select, Table, ScrollArea, Center, Loader, Text, Button,
} from "@mantine/core";
import { IconDownload } from "@tabler/icons-react";
import { notifications } from "@mantine/notifications";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

const thisYear = new Date().getFullYear();
const years = [0, 1, 2, 3].map((d) => String(thisYear - d));

export default function PurchasePeriodicTab() {
  const [granularity, setGranularity] = useState("month");
  const [year, setYear] = useState(String(thisYear));

  const { data, isLoading } = useQuery({
    queryKey: ["purchase-periodic", granularity, year],
    queryFn: async () => (await api.get("/purchasing/reports/periodic/", { params: { granularity, year } })).data,
  });
  const rows = data?.rows ?? [];
  const totals = data?.totals ?? { count: 0, subtotal: 0, tax: 0, total: 0 };

  const exportCsv = async () => {
    try {
      const res = await api.get("/purchasing/reports/periodic/", { params: { granularity, year, export: "csv" }, responseType: "blob" });
      const url = URL.createObjectURL(new Blob([res.data], { type: "text/csv" }));
      const a = document.createElement("a");
      a.href = url; a.download = `pembelian-${granularity}-${year}.csv`; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 30_000);
    } catch { notifications.show({ color: "red", message: "Gagal mengunduh CSV" }); }
  };

  return (
    <Card withBorder padding={0} radius="md">
      <Group justify="space-between" p="md" wrap="wrap">
        <Group gap="xs">
          <SegmentedControl value={granularity} onChange={setGranularity} data={[{ label: "Per Bulan", value: "month" }, { label: "Per Triwulan", value: "quarter" }]} />
          <Select w={110} data={years} value={year} onChange={(v) => setYear(v ?? String(thisYear))} />
        </Group>
        <Button variant="light" leftSection={<IconDownload size={16} />} onClick={exportCsv}>Ekspor CSV</Button>
      </Group>
      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : (
        <ScrollArea>
          <Table striped highlightOnHover verticalSpacing="sm" miw={560}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Periode</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Jumlah Tagihan</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Subtotal</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>PPN</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Total</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {rows.map((r: any) => (
                <Table.Tr key={r.period}>
                  <Table.Td>{r.label}</Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{r.count}</Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.subtotal)}</Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.tax)}</Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.total)}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
            <Table.Tfoot>
              <Table.Tr style={{ fontWeight: 700 }}>
                <Table.Td>TOTAL {year}</Table.Td>
                <Table.Td style={{ textAlign: "right" }}>{totals.count}</Table.Td>
                <Table.Td style={{ textAlign: "right" }}>{formatIDR(totals.subtotal)}</Table.Td>
                <Table.Td style={{ textAlign: "right" }}>{formatIDR(totals.tax)}</Table.Td>
                <Table.Td style={{ textAlign: "right" }}>{formatIDR(totals.total)}</Table.Td>
              </Table.Tr>
            </Table.Tfoot>
          </Table>
        </ScrollArea>
      )}
    </Card>
  );
}
