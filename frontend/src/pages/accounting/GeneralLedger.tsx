import { useState } from "react";
import {
  Card,
  Table,
  Group,
  Select,
  ScrollArea,
  Center,
  Loader,
  Text,
} from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";
import { useAccounts } from "../../lib/useAccounts";
import { formatIDR } from "../../lib/format";

export default function GeneralLedger() {
  const { data: accounts = [] } = useAccounts({ is_group: false });
  const [account, setAccount] = useState<string | null>(null);
  const [from, setFrom] = useState<Date | null>(null);
  const [to, setTo] = useState<Date | null>(null);

  const params = {
    account: account || undefined,
    date_from: from ? dayjs(from).format("YYYY-MM-DD") : undefined,
    date_to: to ? dayjs(to).format("YYYY-MM-DD") : undefined,
  };
  const { data, isLoading } = useQuery({
    queryKey: ["report", "general-ledger", params],
    queryFn: async () => (await api.get("/accounting/reports/general-ledger/", { params })).data,
  });
  const rows = data?.rows ?? [];

  return (
    <Card withBorder padding={0} radius="md">
      <Group p="md">
        <Select
          placeholder="Semua akun"
          searchable
          clearable
          w={300}
          data={accounts.map((a) => ({ value: String(a.id), label: `${a.code} - ${a.name}` }))}
          value={account}
          onChange={setAccount}
        />
        <DateInput placeholder="Dari" valueFormat="DD/MM/YYYY" clearable value={from} onChange={setFrom} />
        <DateInput placeholder="Sampai" valueFormat="DD/MM/YYYY" clearable value={to} onChange={setTo} />
      </Group>

      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : rows.length === 0 ? (
        <Center p="xl"><Text c="dimmed" size="sm">Tidak ada transaksi.</Text></Center>
      ) : (
        <ScrollArea>
          <Table striped verticalSpacing="sm" miw={720}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Tanggal</Table.Th>
                <Table.Th>Nomor</Table.Th>
                <Table.Th>Akun</Table.Th>
                <Table.Th>Keterangan</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Debit</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Kredit</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Saldo</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {rows.map((r: any, i: number) => (
                <Table.Tr key={i}>
                  <Table.Td>{dayjs(r.date).format("DD/MM/YYYY")}</Table.Td>
                  <Table.Td><Text ff="monospace" size="sm">{r.number}</Text></Table.Td>
                  <Table.Td><Text size="sm">{r.code} - {r.name}</Text></Table.Td>
                  <Table.Td>{r.description || "—"}</Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{Number(r.debit) ? formatIDR(r.debit) : "—"}</Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{Number(r.credit) ? formatIDR(r.credit) : "—"}</Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.balance)}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
      )}
    </Card>
  );
}
