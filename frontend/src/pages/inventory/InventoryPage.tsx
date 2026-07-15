import { Tabs } from "@mantine/core";
import { IconBox, IconBuildingWarehouse, IconArrowsExchange, IconVaccine, IconAlertTriangle, IconClipboardCheck } from "@tabler/icons-react";
import { PageHeader } from "../../components/PageHeader";
import StockOnHandTab from "./StockOnHandTab";
import WarehousesTab from "./WarehousesTab";
import StockMovesTab from "./StockMovesTab";
import BatchesTab from "./BatchesTab";
import ExpiringTab from "./ExpiringTab";
import OpnameTab from "./OpnameTab";

export default function InventoryPage() {
  return (
    <>
      <PageHeader title="Inventaris" subtitle="Gudang, stok, batch/ED & stok opname" />
      <Tabs defaultValue="stok" keepMounted={false}>
        <Tabs.List mb="lg">
          <Tabs.Tab value="stok" leftSection={<IconBox size={16} />}>Stok</Tabs.Tab>
          <Tabs.Tab value="batch" leftSection={<IconVaccine size={16} />}>Batch / ED</Tabs.Tab>
          <Tabs.Tab value="ed" leftSection={<IconAlertTriangle size={16} />}>Kedaluwarsa</Tabs.Tab>
          <Tabs.Tab value="opname" leftSection={<IconClipboardCheck size={16} />}>Stok Opname</Tabs.Tab>
          <Tabs.Tab value="gudang" leftSection={<IconBuildingWarehouse size={16} />}>Gudang</Tabs.Tab>
          <Tabs.Tab value="mutasi" leftSection={<IconArrowsExchange size={16} />}>Mutasi Stok</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="stok"><StockOnHandTab /></Tabs.Panel>
        <Tabs.Panel value="batch"><BatchesTab /></Tabs.Panel>
        <Tabs.Panel value="ed"><ExpiringTab /></Tabs.Panel>
        <Tabs.Panel value="opname"><OpnameTab /></Tabs.Panel>
        <Tabs.Panel value="gudang"><WarehousesTab /></Tabs.Panel>
        <Tabs.Panel value="mutasi"><StockMovesTab /></Tabs.Panel>
      </Tabs>
    </>
  );
}
