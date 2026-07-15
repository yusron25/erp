import { useState } from "react";
import { Card, Group, SegmentedControl, Table, Text, Badge, ScrollArea, Center, Loader } from "@mantine/core";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";
import { formatNum } from "../../lib/format";

export default function ExpiringTab() {
  const [days, setDays] = useState("90");
  const { data, isLoading } = useQuery({
    queryKey: ["expiring", days],
    queryFn: async () => (await api.get("/inventory/reports/expiring/", { params: { days } })).data,
  });
  const rows = data?.rows ?? [];

  return (
    <Card withBorder padding={0} radius="md">
      <Group justify="space-between" p="md">
        <Text fw={600}>Batch mendekati / melewati kedaluwarsa</Text>
        <Group gap="xs">
          <Text size="sm" c="dimmed">Ambang:</Text>
          <SegmentedControl
            size="xs"
            value={days}
            onChange={setDays}
            data={[
              { label: "30 hari", value: "30" },
              { label: "90 hari", value: "90" },
              { label: "180 hari", value: "180" },
            ]}
          />
        </Group>
      </Group>
      {isLoading ? (
        <Center p="xl"><Loader size="sm" /></Center>
      ) : rows.length === 0 ? (
        <Center p="xl"><Text c="dimmed" size="sm">Tidak ada batch yang mendekati kedaluwarsa.</Text></Center>
      ) : (
        <ScrollArea>
          <Table striped highlightOnHover verticalSpacing="sm" miw={640}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Produk</Table.Th>
                <Table.Th>No. Batch</Table.Th>
                <Table.Th>Kedaluwarsa</Table.Th>
                <Table.Th>Sisa Hari</Table.Th>
                <Table.Th style={{ textAlign: "right" }}>Sisa Stok</Table.Th>
                <Table.Th>Pemasok</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {rows.map((r: any) => (
                <Table.Tr key={r.id}>
                  <Table.Td>{r.product}</Table.Td>
                  <Table.Td><Text ff="monospace" size="sm">{r.batch_number}</Text></Table.Td>
                  <Table.Td>{dayjs(r.expiry_date).format("DD/MM/YYYY")}</Table.Td>
                  <Table.Td>
                    <Badge variant="light" color={r.expired ? "red" : r.days_left <= 30 ? "orange" : "yellow"}>
                      {r.expired ? "Kedaluwarsa" : `${r.days_left} hari`}
                    </Badge>
                  </Table.Td>
                  <Table.Td style={{ textAlign: "right" }}>{formatNum(r.on_hand)}</Table.Td>
                  <Table.Td>{r.supplier ?? "—"}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
      )}
    </Card>
  );
}
