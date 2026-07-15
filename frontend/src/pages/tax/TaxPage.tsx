import { Tabs } from "@mantine/core";
import { IconReceipt2, IconCertificate, IconReportAnalytics } from "@tabler/icons-react";
import { PageHeader } from "../../components/PageHeader";
import FakturPajakTab from "./FakturPajakTab";
import WithholdingTab from "./WithholdingTab";
import TaxRecap from "./TaxRecap";

export default function TaxPage() {
  return (
    <>
      <PageHeader title="Tax" subtitle="PPN, PPh, dan e-Faktur — menarik data dari Invoicing & Purchasing" />
      <Tabs defaultValue="faktur" keepMounted={false}>
        <Tabs.List mb="lg">
          <Tabs.Tab value="faktur" leftSection={<IconReceipt2 size={16} />}>Faktur Pajak (PPN)</Tabs.Tab>
          <Tabs.Tab value="pph" leftSection={<IconCertificate size={16} />}>PPh — Bukti Potong</Tabs.Tab>
          <Tabs.Tab value="rekap" leftSection={<IconReportAnalytics size={16} />}>Rekap SPT</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="faktur"><FakturPajakTab /></Tabs.Panel>
        <Tabs.Panel value="pph"><WithholdingTab /></Tabs.Panel>
        <Tabs.Panel value="rekap"><TaxRecap /></Tabs.Panel>
      </Tabs>
    </>
  );
}
