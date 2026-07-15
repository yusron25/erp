import {
  Card,
  Group,
  Text,
  Stack,
  Table,
  ScrollArea,
  Center,
  Loader,
  Badge,
  Alert,
  ThemeIcon,
} from "@mantine/core";
import { IconAlertTriangle, IconCar } from "@tabler/icons-react";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

const DOC_TYPE: Record<string, string> = { STNK: "STNK", KIR: "KIR", INSURANCE: "Asuransi", TAX: "Pajak" };

export default function FleetSummary() {
  const expiry = useQuery({
    queryKey: ["fleet-expiry"],
    queryFn: async () => (await api.get("/fleet/reports/document-expiry/", { params: { days: 60 } })).data,
  });
  const costs = useQuery({
    queryKey: ["fleet-costs"],
    queryFn: async () => (await api.get("/fleet/reports/vehicle-costs/")).data,
  });

  const rows = expiry.data?.rows ?? [];
  const expiredCount = rows.filter((r: any) => r.status === "expired").length;

  return (
    <Stack>
      <Text fw={700} size="sm" c="dimmed" tt="uppercase">Reminder Dokumen (≤ 60 hari)</Text>
      {expiry.isLoading ? (
        <Center p="md"><Loader size="sm" /></Center>
      ) : rows.length === 0 ? (
        <Alert color="teal" variant="light">Tidak ada dokumen yang akan kedaluwarsa dalam 60 hari. 👍</Alert>
      ) : (
        <>
          {expiredCount > 0 && (
            <Alert color="red" variant="light" icon={<IconAlertTriangle size={18} />}>
              {expiredCount} dokumen sudah kedaluwarsa — segera perpanjang.
            </Alert>
          )}
          <Card withBorder padding={0} radius="md">
            <ScrollArea>
              <Table striped verticalSpacing="sm" miw={520}>
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th>Kendaraan</Table.Th>
                    <Table.Th>Dokumen</Table.Th>
                    <Table.Th>Nomor</Table.Th>
                    <Table.Th>Masa Berlaku</Table.Th>
                    <Table.Th>Status</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {rows.map((r: any) => (
                    <Table.Tr key={r.id}>
                      <Table.Td>{r.vehicle}</Table.Td>
                      <Table.Td>{DOC_TYPE[r.doc_type] ?? r.doc_type}</Table.Td>
                      <Table.Td>{r.number || "—"}</Table.Td>
                      <Table.Td>{dayjs(r.expiry_date).format("DD/MM/YYYY")}</Table.Td>
                      <Table.Td>
                        <Badge variant="light" color={r.status === "expired" ? "red" : "orange"}>
                          {r.status === "expired" ? `Kedaluwarsa ${-r.days_until} hr` : `${r.days_until} hr lagi`}
                        </Badge>
                      </Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </ScrollArea>
          </Card>
        </>
      )}

      <Text fw={700} size="sm" c="dimmed" tt="uppercase" mt="md">Biaya per Kendaraan</Text>
      <Card withBorder padding={0} radius="md">
        {costs.isLoading ? (
          <Center p="md"><Loader size="sm" /></Center>
        ) : (costs.data?.rows ?? []).length === 0 ? (
          <Center p="md"><Group gap="xs" c="dimmed"><IconCar size={18} /><Text size="sm">Belum ada kendaraan.</Text></Group></Center>
        ) : (
          <ScrollArea>
            <Table striped verticalSpacing="sm" miw={520}>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Kendaraan</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Servis</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>BBM</Table.Th>
                  <Table.Th style={{ textAlign: "right" }}>Total</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {costs.data.rows.map((r: any) => (
                  <Table.Tr key={r.id}>
                    <Table.Td><Text size="sm">{r.plate} · {r.name}</Text></Table.Td>
                    <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.maintenance)}</Table.Td>
                    <Table.Td style={{ textAlign: "right" }}>{formatIDR(r.fuel)}</Table.Td>
                    <Table.Td style={{ textAlign: "right" }}><b>{formatIDR(r.total)}</b></Table.Td>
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
