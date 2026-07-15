import { Tabs } from "@mantine/core";
import {
  IconCar,
  IconFileText,
  IconTool,
  IconGasStation,
  IconLayoutDashboard,
} from "@tabler/icons-react";
import { PageHeader } from "../../components/PageHeader";
import VehiclesTab from "./VehiclesTab";
import DocumentsTab from "./DocumentsTab";
import MaintenanceTab from "./MaintenanceTab";
import FuelTab from "./FuelTab";
import FleetSummary from "./FleetSummary";

export default function FleetPage() {
  return (
    <>
      <PageHeader title="Fleet" subtitle="Kendaraan, dokumen, servis & BBM — biaya servis auto-posting ke Accounting" />
      <Tabs defaultValue="ringkasan" keepMounted={false}>
        <Tabs.List mb="lg">
          <Tabs.Tab value="ringkasan" leftSection={<IconLayoutDashboard size={16} />}>Ringkasan</Tabs.Tab>
          <Tabs.Tab value="kendaraan" leftSection={<IconCar size={16} />}>Kendaraan</Tabs.Tab>
          <Tabs.Tab value="dokumen" leftSection={<IconFileText size={16} />}>Dokumen</Tabs.Tab>
          <Tabs.Tab value="servis" leftSection={<IconTool size={16} />}>Servis</Tabs.Tab>
          <Tabs.Tab value="bbm" leftSection={<IconGasStation size={16} />}>BBM</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="ringkasan"><FleetSummary /></Tabs.Panel>
        <Tabs.Panel value="kendaraan"><VehiclesTab /></Tabs.Panel>
        <Tabs.Panel value="dokumen"><DocumentsTab /></Tabs.Panel>
        <Tabs.Panel value="servis"><MaintenanceTab /></Tabs.Panel>
        <Tabs.Panel value="bbm"><FuelTab /></Tabs.Panel>
      </Tabs>
    </>
  );
}
