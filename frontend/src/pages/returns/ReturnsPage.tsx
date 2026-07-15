import { Tabs } from "@mantine/core";
import { IconArrowBackUp, IconTruckReturn } from "@tabler/icons-react";
import { PageHeader } from "../../components/PageHeader";
import SalesReturnTab from "./SalesReturnTab";
import PurchaseReturnTab from "./PurchaseReturnTab";

export default function ReturnsPage() {
  return (
    <>
      <PageHeader title="Retur Barang" subtitle="Retur dari pelanggan (per batch) & retur ke pemasok" />
      <Tabs defaultValue="jual" keepMounted={false}>
        <Tabs.List mb="lg">
          <Tabs.Tab value="jual" leftSection={<IconArrowBackUp size={16} />}>Retur Penjualan</Tabs.Tab>
          <Tabs.Tab value="beli" leftSection={<IconTruckReturn size={16} />}>Retur Pembelian</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="jual"><SalesReturnTab /></Tabs.Panel>
        <Tabs.Panel value="beli"><PurchaseReturnTab /></Tabs.Panel>
      </Tabs>
    </>
  );
}
