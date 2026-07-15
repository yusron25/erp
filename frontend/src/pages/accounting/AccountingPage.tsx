import { Tabs } from "@mantine/core";
import {
  IconList,
  IconBook2,
  IconScale,
  IconNotebook,
  IconReportMoney,
  IconBuildingBank,
} from "@tabler/icons-react";
import { PageHeader } from "../../components/PageHeader";
import ChartOfAccounts from "./ChartOfAccounts";
import Journals from "./Journals";
import TrialBalance from "./TrialBalance";
import GeneralLedger from "./GeneralLedger";
import IncomeStatement from "./IncomeStatement";
import BalanceSheet from "./BalanceSheet";

export default function AccountingPage() {
  return (
    <>
      <PageHeader title="Accounting" subtitle="Bagan akun, jurnal, dan laporan keuangan" />
      <Tabs defaultValue="akun" keepMounted={false}>
        <Tabs.List mb="lg">
          <Tabs.Tab value="akun" leftSection={<IconList size={16} />}>Bagan Akun</Tabs.Tab>
          <Tabs.Tab value="jurnal" leftSection={<IconBook2 size={16} />}>Jurnal</Tabs.Tab>
          <Tabs.Tab value="neraca-saldo" leftSection={<IconScale size={16} />}>Neraca Saldo</Tabs.Tab>
          <Tabs.Tab value="buku-besar" leftSection={<IconNotebook size={16} />}>Buku Besar</Tabs.Tab>
          <Tabs.Tab value="laba-rugi" leftSection={<IconReportMoney size={16} />}>Laba Rugi</Tabs.Tab>
          <Tabs.Tab value="neraca" leftSection={<IconBuildingBank size={16} />}>Neraca</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="akun"><ChartOfAccounts /></Tabs.Panel>
        <Tabs.Panel value="jurnal"><Journals /></Tabs.Panel>
        <Tabs.Panel value="neraca-saldo"><TrialBalance /></Tabs.Panel>
        <Tabs.Panel value="buku-besar"><GeneralLedger /></Tabs.Panel>
        <Tabs.Panel value="laba-rugi"><IncomeStatement /></Tabs.Panel>
        <Tabs.Panel value="neraca"><BalanceSheet /></Tabs.Panel>
      </Tabs>
    </>
  );
}
