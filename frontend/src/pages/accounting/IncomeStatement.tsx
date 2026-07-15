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
  ThemeIcon,
} from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { IconTrendingUp } from "@tabler/icons-react";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

function Section({ title, items, total }: { title: string; items: any[]; total: string }) {
  return (
    <Card withBorder radius="md" padding={0}>
      <Group justify="space-between" p="sm" px="md">
        <Text fw={700}>{title}</Text>
        <Text fw={700}>{formatIDR(total)}</Text>
      </Group>
      <ScrollArea>
        <Table verticalSpacing="xs" miw={280}>
          <Table.Tbody>
            {items.length === 0 ? (
              <Table.Tr><Table.Td><Text c="dimmed" size="sm">—</Text></Table.Td></Table.Tr>
            ) : (
              items.map((it) => (
                <Table.Tr key={it.code}>
                  <Table.Td><Text size="sm">{it.code} - {it.name}</Text></Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatIDR(it.amount)}</Table.Td>
                </Table.Tr>
              ))
            )}
          </Table.Tbody>
        </Table>
      </ScrollArea>
    </Card>
  );
}

export default function IncomeStatement() {
  const [from, setFrom] = useState<Date | null>(null);
  const [to, setTo] = useState<Date | null>(null);
  const params = {
    date_from: from ? dayjs(from).format("YYYY-MM-DD") : undefined,
    date_to: to ? dayjs(to).format("YYYY-MM-DD") : undefined,
  };
  const { data, isLoading } = useQuery({
    queryKey: ["report", "income-statement", params],
    queryFn: async () => (await api.get("/accounting/reports/income-statement/", { params })).data,
  });

  return (
    <Stack>
      <Group>
        <DateInput placeholder="Dari" valueFormat="DD/MM/YYYY" clearable value={from} onChange={setFrom} />
        <DateInput placeholder="Sampai" valueFormat="DD/MM/YYYY" clearable value={to} onChange={setTo} />
      </Group>

      {isLoading || !data ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : (
        <>
          <SimpleGrid cols={{ base: 1, md: 2 }}>
            <Section title="Pendapatan" items={data.income} total={data.total_income} />
            <Section title="Beban" items={data.expense} total={data.total_expense} />
          </SimpleGrid>

          <Card withBorder radius="md" bg="var(--mantine-color-indigo-0)">
            <Group justify="space-between">
              <Group>
                <ThemeIcon size={42} radius="md" variant="light" color={Number(data.net_income) >= 0 ? "teal" : "red"}>
                  <IconTrendingUp size={24} />
                </ThemeIcon>
                <Text fw={700} size="lg">Laba / Rugi Bersih</Text>
              </Group>
              <Text fw={800} fz={26} c={Number(data.net_income) >= 0 ? "teal" : "red"}>
                {formatIDR(data.net_income)}
              </Text>
            </Group>
          </Card>
        </>
      )}
    </Stack>
  );
}
