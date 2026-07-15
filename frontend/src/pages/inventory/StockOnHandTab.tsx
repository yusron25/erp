import { useState } from "react";
import { Card, Table, ScrollArea, Center, Loader, Text, Select, Stack } from "@mantine/core";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import { formatNum } from "../../lib/format";

export default function StockOnHandTab() {
  const [warehouse, setWarehouse] = useState<string | null>(null);

  const warehouses = useQuery({
    queryKey: ["inventory-warehouses", "options"],
    queryFn: async () =>
      (await api.get("/inventory/warehouses/", { params: { page_size: 1000 } })).data,
  });
  const warehouseOptions = (warehouses.data?.results ?? []).map((w: any) => ({
    value: String(w.id),
    label: w.name,
  }));

  const onHand = useQuery({
    queryKey: ["inventory-on-hand", warehouse],
    queryFn: async () =>
      (
        await api.get("/inventory/reports/on-hand/", {
          params: { warehouse: warehouse || undefined },
        })
      ).data,
  });

  const rows = onHand.data?.rows ?? [];

  return (
    <Stack>
      <Select
        placeholder="Semua gudang"
        clearable
        data={warehouseOptions}
        value={warehouse}
        onChange={setWarehouse}
        w={280}
      />
      <Card withBorder padding={0} radius="md">
        {onHand.isLoading ? (
          <Center p="xl"><Loader size="sm" /></Center>
        ) : rows.length === 0 ? (
          <Center p="xl"><Text c="dimmed" size="sm">Belum ada stok.</Text></Center>
        ) : (
          <ScrollArea>
            <Table striped verticalSpacing="sm" miw={520}>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Produk</Table.Th>
                  <Table.Th>Gudang</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Qty</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {rows.map((r: any) => (
                  <Table.Tr key={`${r.product_id}-${r.warehouse_id}`}>
                    <Table.Td>{r.product}</Table.Td>
                    <Table.Td>{r.warehouse}</Table.Td>
                    <Table.Td style={{ textAlign: "right" }}>{formatNum(r.quantity)}</Table.Td>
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
