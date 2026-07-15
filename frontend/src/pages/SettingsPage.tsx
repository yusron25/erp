import { useQuery } from "@tanstack/react-query";
import { Card, Stack, Group, Text, Loader, Center, SimpleGrid, Tabs } from "@mantine/core";
import { IconBuilding, IconFileInvoice, IconBell, IconShieldLock } from "@tabler/icons-react";
import { PageHeader } from "../components/PageHeader";
import { TwoFactorCard } from "../components/TwoFactorCard";
import InvoiceTemplateTab from "./settings/InvoiceTemplateTab";
import NotificationsTab from "./settings/NotificationsTab";
import { api } from "../lib/api";

function Row({ label, value }: { label: string; value?: string }) {
  return (
    <Group justify="space-between" py={6} style={{ borderBottom: "1px solid var(--mantine-color-gray-2)" }}>
      <Text c="dimmed" size="sm">{label}</Text>
      <Text fw={600} size="sm">{value || "—"}</Text>
    </Group>
  );
}

function GeneralTab() {
  const { data, isLoading } = useQuery({
    queryKey: ["/companies/"],
    queryFn: async () => (await api.get("/companies/")).data,
  });
  const company = data?.results?.[0];
  if (isLoading) return <Center p="xl"><Loader size="sm" /></Center>;
  return (
    <SimpleGrid cols={{ base: 1, md: 2 }} spacing="lg">
      <Card withBorder radius="md" padding="lg">
        <Text fw={700} mb="sm">Profil Perusahaan</Text>
        <Stack gap={0}>
          <Row label="Nama" value={company?.name} />
          <Row label="Nama Legal" value={company?.legal_name} />
          <Row label="NPWP" value={company?.npwp} />
          <Row label="Mata Uang" value={company?.currency} />
          <Row label="Telepon" value={company?.phone} />
          <Row label="Email" value={company?.email} />
        </Stack>
      </Card>
      <Card withBorder radius="md" padding="lg" bg="var(--mantine-color-gray-0)">
        <Text fw={700} mb="sm">Sistem</Text>
        <Stack gap={0}>
          <Row label="Versi" value="0.2.0" />
          <Row label="Lokalisasi" value="Indonesia (IDR)" />
          <Row label="API Docs" value="/api/docs/" />
          <Row label="Admin Django" value="/admin/" />
        </Stack>
      </Card>
    </SimpleGrid>
  );
}

export default function SettingsPage() {
  return (
    <>
      <PageHeader title="Pengaturan" subtitle="Profil perusahaan, template faktur, notifikasi & keamanan" />
      <Tabs defaultValue="umum" keepMounted={false}>
        <Tabs.List mb="lg">
          <Tabs.Tab value="umum" leftSection={<IconBuilding size={16} />}>Umum</Tabs.Tab>
          <Tabs.Tab value="template" leftSection={<IconFileInvoice size={16} />}>Template Faktur</Tabs.Tab>
          <Tabs.Tab value="notif" leftSection={<IconBell size={16} />}>Notifikasi</Tabs.Tab>
          <Tabs.Tab value="keamanan" leftSection={<IconShieldLock size={16} />}>Keamanan</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="umum"><GeneralTab /></Tabs.Panel>
        <Tabs.Panel value="template"><InvoiceTemplateTab /></Tabs.Panel>
        <Tabs.Panel value="notif"><NotificationsTab /></Tabs.Panel>
        <Tabs.Panel value="keamanan"><TwoFactorCard /></Tabs.Panel>
      </Tabs>
    </>
  );
}
