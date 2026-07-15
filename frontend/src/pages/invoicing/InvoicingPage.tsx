import { Tabs } from "@mantine/core";
import { IconFileInvoice, IconClockDollar } from "@tabler/icons-react";
import { PageHeader } from "../../components/PageHeader";
import { TradeDocumentPage } from "../../components/TradeDocumentPage";
import { AgingReport } from "../../components/AgingReport";

export default function InvoicingPage() {
  return (
    <>
      <PageHeader title="Invoicing" subtitle="Faktur penjualan & piutang (AR) — auto-posting ke Accounting" />
      <Tabs defaultValue="faktur" keepMounted={false}>
        <Tabs.List mb="lg">
          <Tabs.Tab value="faktur" leftSection={<IconFileInvoice size={16} />}>Faktur Penjualan</Tabs.Tab>
          <Tabs.Tab value="aging" leftSection={<IconClockDollar size={16} />}>Umur Piutang</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="faktur">
          <TradeDocumentPage
            endpoint="/invoicing/sales-invoices/"
            docNoun="Faktur"
            partnerKinds={["customer", "both"]}
            partnerLabel="Pelanggan"
            taxNature="output"
            priceField="sale_price"
            taxField="sale_tax"
            pdfAction
            customerPricing
            batchSelect
            eligibilityUrl="/invoicing/reports/customer-credit/"
          />
        </Tabs.Panel>
        <Tabs.Panel value="aging">
          <AgingReport endpoint="/invoicing/reports/ar-aging/" partyLabel="Pelanggan" />
        </Tabs.Panel>
      </Tabs>
    </>
  );
}
