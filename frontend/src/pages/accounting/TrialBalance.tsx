import { useState } from "react";
import {
  Card,
  Table,
  Group,
  Badge,
  ScrollArea,
  Center,
  Loader,
  Text,
} from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";
import { formatIDR, accountTypeColor, accountTypeLabel } from "../../lib/format";

export default function TrialBalance() {
  const [from, setFrom] = useState<Date | null>(null);
  const [to, setTo] = useState<Date | null>(null);
  const params = {
    date_from: from ? dayjs(from).format("YYYY-MM-DD") : undefined,
    date_to: to ? dayjs(to).format("YYYY-MM-DD") : undefined,
  };
  const { data, isLoading } = useQuery({
    queryKey: ["report", "trial-balance", params],
    queryFn: async () => (await api.get("/accounting/reports/trial-balance/", { params })).data,
  });

  const rows = data?.rows ?? [];

  return (
    <Card withBorder padding={0} radius="md">
      <Group p="md" justify="space-between">
        <Group>
          <DateInput placeholder="Dari tanggal" valueFormat="DD/MM/YYYY" clearable value={from} onChange={setFrom} />
          <DateInput placeholder="Sampai tanggal" valueFormat="DD/MM/YYYY" clearable value={to} onChange={setTo} />
        </Group>
        {data && (
          <Badge color={data.balanced ? "teal" : "red"} variant="light" size="lg">
            {data.balanced ? "Seimbang" : "Tidak seimbang"}
          </Badge>
        )}
      </Group>

      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : rows.length === 0 ? (
        <Center p="xl"><Text c="dimmed" size="sm">Belum ada jurnal terposting.</Text></Center>
      ) : (
        <ScrollArea>
          <Table striped verticalSpacing="sm" miw={560}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Kode</Table.Th>
                <Table.Th>Akun</Table.Th>
                <Table.Th>Tipe</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Debit</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Kredit</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {rows.map((r: any) => (
                <Table.Tr key={r.account_id}>
                  <Table.Td><Text ff="monospace">{r.code}</Text></Table.Td>
                  <Table.Td>{r.name}</Table.Td>
                  <Table.Td>
                    <Badge size="sm" variant="light" color={accountTypeColor(r.type)}>
                      {accountTypeLabel(r.type)}
                    </Badge>
                  </Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.debit)}</Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.credit)}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
            <Table.Tfoot>
              <Table.Tr style={{ fontWeight: 700 }}>
                <Table.Td colSpan={3}>Total</Table.Td>
                <Table.Td style={{ textAlign: "right" }}>{formatIDR(data.total_debit)}</Table.Td>
                <Table.Td style={{ textAlign: "right" }}>{formatIDR(data.total_credit)}</Table.Td>
              </Table.Tr>
            </Table.Tfoot>
          </Table>
        </ScrollArea>
      )}
    </Card>
  );
}
