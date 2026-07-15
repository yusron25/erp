import { Card, SimpleGrid, Text, Group, Table, ScrollArea, Center, Loader, Progress, Badge, Stack } from "@mantine/core";
import { IconCash, IconClockDollar, IconBuildingWarehouse, IconShoppingCart } from "@tabler/icons-react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import { formatIDR, formatNum } from "../../lib/format";

function StatCard({ icon, label, value, color }: { icon: React.ReactNode; label: string; value: string; color: string }) {
  return (
    <Card withBorder radius="md" padding="md">
      <Group gap="sm">
        <Badge variant="light" color={color} size="lg" circle p="xs">{icon}</Badge>
        <div>
          <Text size="xs" c="dimmed">{label}</Text>
          <Text fw={700} size="lg">{value}</Text>
        </div>
      </Group>
    </Card>
  );
}

export default function ConversionDashboardTab() {
  const { data, isLoading } = useQuery({
    queryKey: ["purchase-conversion"],
    queryFn: async () => (await api.get("/purchasing/reports/conversion/")).data,
  });

  if (isLoading) return <Center p="xl"><Loader size="sm" /></Center>;
  const rows = data?.rows ?? [];
  const t = data?.totals ?? { purchased: 0, money: 0, receivable: 0, stock_value: 0 };
  const denom = Number(t.money) + Number(t.receivable) + Number(t.stock_value) || 1;
  const pct = (n: number) => (Number(n) / denom) * 100;

  return (
    <Stack>
      <SimpleGrid cols={{ base: 1, sm: 2, lg: 4 }}>
        <StatCard icon={<IconCash size={16} />} color="teal" label="Sudah jadi uang (terbayar)" value={formatIDR(t.money)} />
        <StatCard icon={<IconClockDollar size={16} />} color="orange" label="Masih piutang (belum bayar)" value={formatIDR(t.receivable)} />
        <StatCard icon={<IconBuildingWarehouse size={16} />} color="blue" label="Belum terjual (nilai stok)" value={formatIDR(t.stock_value)} />
        <StatCard icon={<IconShoppingCart size={16} />} color="grape" label="Total nilai pembelian" value={formatIDR(t.purchased)} />
      </SimpleGrid>

      <Card withBorder radius="md" padding="md">
        <Text size="sm" fw={600} mb="xs">Komposisi barang yang dibeli</Text>
        <Progress.Root size={26}>
          <Progress.Section value={pct(t.money)} color="teal"><Progress.Label>Uang</Progress.Label></Progress.Section>
          <Progress.Section value={pct(t.receivable)} color="orange"><Progress.Label>Piutang</Progress.Label></Progress.Section>
          <Progress.Section value={pct(t.stock_value)} color="blue"><Progress.Label>Stok</Progress.Label></Progress.Section>
        </Progress.Root>
        <Group mt="xs" gap="lg">
          <Text size="xs" c="teal">● Terbayar {formatIDR(t.money)}</Text>
          <Text size="xs" c="orange">● Piutang {formatIDR(t.receivable)}</Text>
          <Text size="xs" c="blue">● Stok {formatIDR(t.stock_value)}</Text>
        </Group>
      </Card>

      <Card withBorder padding={0} radius="md">
        <Text fw={600} p="md" pb="xs">Per produk</Text>
        {rows.length === 0 ? (
          <Center p="xl"><Text c="dimmed" size="sm">Belum ada data.</Text></Center>
        ) : (
          <ScrollArea>
            <Table striped highlightOnHover verticalSpacing="sm" miw={780}>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Produk</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Nilai Beli</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Jadi Uang</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Piutang</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Sisa Stok</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Nilai Stok</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {rows.map((r: any) => (
                  <Table.Tr key={r.product_id}>
                    <Table.Td>{r.product}</Table.Td>
                    <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.purchased_value)}</Table.Td>
                    <Table.Td style={{ textAlign: "right", color: "var(--mantine-color-teal-7)" }}>{formatIDR(r.money_value)}</Table.Td>
                    <Table.Td style={{ textAlign: "right", color: "var(--mantine-color-orange-7)" }}>{formatIDR(r.receivable_value)}</Table.Td>
                    <Table.Td style={{ textAlign: "right" }}>{formatNum(r.on_hand)}</Table.Td>
                    <Table.Td style={{ textAlign: "right", color: "var(--mantine-color-blue-7)" }}>{formatIDR(r.stock_value)}</Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </ScrollArea>
        )}
      </Card>
    </Stack>
  );
}
