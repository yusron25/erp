import { useState } from "react";
import {
  Card,
  Table,
  Group,
  TextInput,
  Select,
  Badge,
  ScrollArea,
  Center,
  Loader,
  Text,
} from "@mantine/core";
import { IconSearch } from "@tabler/icons-react";
import { useQuery, keepPreviousData } from "@tanstack/react-query";
import dayjs from "dayjs";
import { PageHeader } from "../components/PageHeader";
import { api } from "../lib/api";

const ACTION: Record<string, { label: string; color: string }> = {
  create: { label: "Buat", color: "teal" },
  update: { label: "Ubah", color: "blue" },
  delete: { label: "Hapus", color: "red" },
  post: { label: "Posting", color: "indigo" },
  pay: { label: "Bayar", color: "grape" },
};

function summarizeChanges(changes: Record<string, any>) {
  if (!changes || Object.keys(changes).length === 0) return "—";
  return Object.entries(changes)
    .slice(0, 4)
    .map(([k, v]) => `${k}: ${v}`)
    .join(", ");
}

export default function AuditLogPage() {
  const [search, setSearch] = useState("");
  const [action, setAction] = useState<string | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["audit-logs", search, action],
    queryFn: async () =>
      (await api.get("/audit-logs/", {
        params: { search: search || undefined, action: action || undefined, page_size: 100, ordering: "-created_at" },
      })).data,
    placeholderData: keepPreviousData,
  });
  const rows = data?.results ?? [];

  return (
    <>
      <PageHeader title="Log Audit" subtitle="Jejak perubahan data (buat / ubah / hapus / posting / bayar)" />
      <Card withBorder padding={0} radius="md">
        <Group justify="space-between" p="md">
          <TextInput
            placeholder="Cari model / objek…"
            leftSection={<IconSearch size={15} />}
            value={search}
            onChange={(e) => setSearch(e.currentTarget.value)}
            w={260}
          />
          <Group>
            <Select
              placeholder="Semua aksi"
              clearable
              w={160}
              data={Object.entries(ACTION).map(([value, v]) => ({ value, label: v.label }))}
              value={action}
              onChange={setAction}
            />
            {data && <Badge variant="light" color="gray" size="lg">{data.count} entri</Badge>}
          </Group>
        </Group>

        {isLoading ? (
          <Center p="xl"><Loader size="sm" /></Center>
        ) : rows.length === 0 ? (
          <Center p="xl"><Text c="dimmed" size="sm">Belum ada log.</Text></Center>
        ) : (
          <ScrollArea>
            <Table striped highlightOnHover verticalSpacing="sm" miw={720}>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Waktu</Table.Th>
                  <Table.Th>Pengguna</Table.Th>
                  <Table.Th>Aksi</Table.Th>
                  <Table.Th>Data</Table.Th>
                  <Table.Th>ID</Table.Th>
                  <Table.Th>Perubahan</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {rows.map((r: any) => (
                  <Table.Tr key={r.id}>
                    <Table.Td><Text size="sm">{dayjs(r.created_at).format("DD/MM/YYYY HH:mm")}</Text></Table.Td>
                    <Table.Td>{r.user_name}</Table.Td>
                    <Table.Td>
                      <Badge variant="light" color={ACTION[r.action]?.color ?? "gray"}>{ACTION[r.action]?.label ?? r.action}</Badge>
                    </Table.Td>
                    <Table.Td>{r.model_name}</Table.Td>
                    <Table.Td><Text ff="monospace" size="sm">{r.object_id}</Text></Table.Td>
                    <Table.Td><Text size="xs" c="dimmed">{summarizeChanges(r.changes)}</Text></Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </ScrollArea>
        )}
      </Card>
    </>
  );
}
