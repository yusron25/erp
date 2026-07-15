import { Tabs } from "@mantine/core";
import { IconShoppingCart, IconClockDollar, IconFileCertificate, IconChartBar, IconLayoutDashboard } from "@tabler/icons-react";
import { PageHeader } from "../../components/PageHeader";
import { TradeDocumentPage } from "../../components/TradeDocumentPage";
import { AgingReport } from "../../components/AgingReport";
import VendorDocumentsTab from "./VendorDocumentsTab";
import PurchasePeriodicTab from "./PurchasePeriodicTab";
import ConversionDashboardTab from "./ConversionDashboardTab";

export default function PurchasingPage() {
  return (
    <>
      <PageHeader title="Purchasing" subtitle="Tagihan pembelian & hutang (AP) — hanya vendor dengan dokumen valid" />
      <Tabs defaultValue="tagihan" keepMounted={false}>
        <Tabs.List mb="lg">
          <Tabs.Tab value="tagihan" leftSection={<IconShoppingCart size={16} />}>Tagihan Pembelian</Tabs.Tab>
          <Tabs.Tab value="dashboard" leftSection={<IconLayoutDashboard size={16} />}>Dashboard</Tabs.Tab>
          <Tabs.Tab value="periodik" leftSection={<IconChartBar size={16} />}>Laporan Periodik</Tabs.Tab>
          <Tabs.Tab value="dokumen" leftSection={<IconFileCertificate size={16} />}>Dokumen Vendor</Tabs.Tab>
          <Tabs.Tab value="aging" leftSection={<IconClockDollar size={16} />}>Umur Hutang</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="tagihan">
          <TradeDocumentPage
            endpoint="/purchasing/vendor-bills/"
            docNoun="Tagihan"
            partnerKinds={["vendor", "both"]}
            partnerLabel="Pemasok"
            taxNature="input"
            priceField="purchase_price"
            taxField="purchase_tax"
            eligibilityUrl="/purchasing/reports/vendor-compliance/"
          />
        </Tabs.Panel>
        <Tabs.Panel value="dashboard">
          <ConversionDashboardTab />
        </Tabs.Panel>
        <Tabs.Panel value="periodik">
          <PurchasePeriodicTab />
        </Tabs.Panel>
        <Tabs.Panel value="dokumen">
          <VendorDocumentsTab />
        </Tabs.Panel>
        <Tabs.Panel value="aging">
          <AgingReport endpoint="/purchasing/reports/ap-aging/" partyLabel="Pemasok" />
        </Tabs.Panel>
      </Tabs>
    </>
  );
}
