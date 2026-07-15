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
  SimpleGrid,
  Stack,
} from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../lib/api";
import { formatIDR } from "../lib/format";

const BUCKETS: { key: string; label: string; color: string }[] = [
  { key: "current", label: "Belum jatuh tempo", color: "teal" },
  { key: "d1_30", label: "1–30 hari", color: "yellow" },
  { key: "d31_60", label: "31–60 hari", color: "orange" },
  { key: "d61_90", label: "61–90 hari", color: "red" },
  { key: "d90_plus", label: "> 90 hari", color: "grape" },
];

export function AgingReport({ endpoint, partyLabel }: { endpoint: string; partyLabel: string }) {
  const [asOf, setAsOf] = useState<Date | null>(null);
  const params = { as_of: asOf ? dayjs(asOf).format("YYYY-MM-DD") : undefined };
  const { data, isLoading } = useQuery({
    queryKey: ["aging", endpoint, params],
    queryFn: async () => (await api.get(endpoint, { params })).data,
  });

  const rows = data?.rows ?? [];

  return (
    <Stack>
      <Group justify="space-between">
        <DateInput placeholder="Per tanggal (default: hari ini)" valueFormat="DD/MM/YYYY" clearable value={asOf} onChange={setAsOf} w={260} />
        {data && <Badge size="lg" variant="light">Total: {formatIDR(data.total)}</Badge>}
      </Group>

      {data && (
        <SimpleGrid cols={{ base: 2, md: 5 }} spacing="sm">
          {BUCKETS.map((b) => (
            <Card key={b.key} withBorder radius="md" padding="sm">
              <Text size="xs" c="dimmed" fw={600}>{b.label}</Text>
              <Text fw={700} c={b.color}>{formatIDR(data.buckets?.[b.key] ?? 0)}</Text>
            </Card>
          ))}
        </SimpleGrid>
      )}

      <Card withBorder padding={0} radius="md">
        {isLoading ? (
          <Center p="xl"><Loader size="sm" /></Center>
        ) : rows.length === 0 ? (
          <Center p="xl"><Text c="dimmed" size="sm">Tidak ada saldo terutang.</Text></Center>
        ) : (
          <ScrollArea>
            <Table striped verticalSpacing="sm" miw={640}>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Nomor</Table.Th>
                  <Table.Th>{partyLabel}</Table.Th>
                  <Table.Th>Jatuh Tempo</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Telat (hari)</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Jumlah</Table.Th>
                  <Table.Th>Umur</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {rows.map((r: any) => {
                  const bucket = BUCKETS.find((b) => b.key === r.bucket);
                  return (
                    <Table.Tr key={r.id}>
                      <Table.Td><Text ff="monospace" size="sm">{r.number}</Text></Table.Td>
                      <Table.Td>{r.partner}</Table.Td>
                      <Table.Td>{r.due_date ? dayjs(r.due_date).format("DD/MM/YYYY") : "—"}</Table.Td>
                      <Table.Td style={{ textAlign: "right" }}>{r.days_overdue}</Table.Td>
                      <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.total)}</Table.Td>
                      <Table.Td><Badge size="sm" variant="light" color={bucket?.color}>{bucket?.label}</Badge></Table.Td>
                    </Table.Tr>
                  );
                })}
              </Table.Tbody>
            </Table>
          </ScrollArea>
        )}
      </Card>
    </Stack>
  );
}
