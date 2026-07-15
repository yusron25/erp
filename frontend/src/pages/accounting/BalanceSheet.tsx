import { useState } from "react";
import {
  Card,
  Table,
  Group,
  ScrollArea,
  Center,
  Loader,
  Text,
  SimpleGrid,
  Stack,
  Badge,
  Divider,
} from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

function Section({ title, items, total, extra }: { title: string; items: any[]; total: string; extra?: { label: string; amount: string } }) {
  return (
    <Card withBorder radius="md" padding={0}>
      <Group justify="space-between" p="sm" px="md" bg="var(--mantine-color-gray-0)">
        <Text fw={700}>{title}</Text>
      </Group>
      <ScrollArea>
        <Table verticalSpacing="xs" miw={280}>
          <Table.Tbody>
            {items.map((it) => (
              <Table.Tr key={it.code}>
                <Table.Td><Text size="sm">{it.code} - {it.name}</Text></Table.Td>
                <Table.Td style={{ textAlign: "right" }}>{formatIDR(it.amount)}</Table.Td>
              </Table.Tr>
            ))}
            {extra && (
              <Table.Tr>
                <Table.Td><Text size="sm" fs="italic">{extra.label}</Text></Table.Td>
                <Table.Td style={{ textAlign: "right" }}>{formatIDR(extra.amount)}</Table.Td>
              </Table.Tr>
            )}
            {items.length === 0 && !extra && (
              <Table.Tr><Table.Td><Text c="dimmed" size="sm">—</Text></Table.Td></Table.Tr>
            )}
          </Table.Tbody>
          <Table.Tfoot>
            <Table.Tr style={{ fontWeight: 700 }}>
              <Table.Td>Total {title}</Table.Td>
              <Table.Td style={{ textAlign: "right" }}>{formatIDR(total)}</Table.Td>
            </Table.Tr>
          </Table.Tfoot>
        </Table>
      </ScrollArea>
    </Card>
  );
}

export default function BalanceSheet() {
  const [asOf, setAsOf] = useState<Date | null>(null);
  const params = { date_to: asOf ? dayjs(asOf).format("YYYY-MM-DD") : undefined };
  const { data, isLoading } = useQuery({
    queryKey: ["report", "balance-sheet", params],
    queryFn: async () => (await api.get("/accounting/reports/balance-sheet/", { params })).data,
  });

  return (
    <Stack>
      <Group justify="space-between">
        <DateInput placeholder="Per tanggal" valueFormat="DD/MM/YYYY" clearable value={asOf} onChange={setAsOf} />
        {data && (
          <Badge color={data.balanced ? "teal" : "red"} variant="light" size="lg">
            {data.balanced ? "Neraca seimbang" : "Tidak seimbang"}
          </Badge>
        )}
      </Group>

      {isLoading || !data ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : (
        <SimpleGrid cols={{ base: 1, md: 2 }}>
          <Section title="Aset" items={data.asset} total={data.total_asset} />
          <Stack>
            <Section title="Liabilitas" items={data.liability} total={data.total_liability} />
            <Section
              title="Ekuitas"
              items={data.equity}
              total={data.total_equity}
              extra={{ label: "Laba berjalan", amount: data.current_earnings }}
            />
            <Divider />
            <Group justify="space-between" px="md">
              <Text fw={700}>Total Liabilitas + Ekuitas</Text>
              <Text fw={800}>{formatIDR(data.total_liability_equity)}</Text>
            </Group>
          </Stack>
        </SimpleGrid>
      )}
    </Stack>
  );
}
