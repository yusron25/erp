import { useState } from "react";
import {
  Flex,
  Box,
  Center,
  Paper,
  TextInput,
  PasswordInput,
  Button,
  Title,
  Text,
  Stack,
  Group,
  ThemeIcon,
  List,
} from "@mantine/core";
import { useForm } from "@mantine/form";
import {
  IconBuildingWarehouse,
  IconShieldLock,
  IconChartBar,
  IconReceipt2,
} from "@tabler/icons-react";
import { notifications } from "@mantine/notifications";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [otpRequired, setOtpRequired] = useState(false);

  const form = useForm({
    initialValues: { username: "", password: "", otp: "" },
    validate: {
      username: (v) => (v ? null : "Wajib diisi"),
      password: (v) => (v ? null : "Wajib diisi"),
    },
  });

  const handleSubmit = form.onSubmit(async (values) => {
    setLoading(true);
    try {
      await login(values.username, values.password, otpRequired ? values.otp : undefined);
      navigate("/");
    } catch (e: any) {
      if (e?.response?.status === 400 && e.response.data?.otp_required) {
        setOtpRequired(true);
        notifications.show({ color: "blue", message: "Masukkan kode dari aplikasi authenticator Anda." });
      } else if (otpRequired) {
        notifications.show({ color: "red", message: "Kode OTP salah atau kedaluwarsa." });
      } else {
        notifications.show({ color: "red", title: "Gagal masuk", message: "Username atau password salah." });
      }
    } finally {
      setLoading(false);
    }
  });

  return (
    <Flex mih="100vh">
      {/* Panel brand (desktop) */}
      <Box
        visibleFrom="md"
        style={{
          flex: 1.1,
          background:
            "linear-gradient(150deg, var(--mantine-color-brand-7) 0%, var(--mantine-color-brand-9) 100%)",
          color: "white",
          padding: "56px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          position: "relative",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            position: "absolute",
            inset: 0,
            backgroundImage:
              "radial-gradient(circle at 80% 15%, rgba(255,255,255,.10), transparent 40%), radial-gradient(circle at 15% 85%, rgba(255,255,255,.08), transparent 40%)",
          }}
        />
        <Group gap="sm" style={{ zIndex: 1 }}>
          <ThemeIcon size={44} radius="md" variant="white" c="brand.7">
            <IconBuildingWarehouse size={26} stroke={1.8} />
          </ThemeIcon>
          <Text fw={800} fz="xl" style={{ letterSpacing: "-0.02em" }}>
            ERP System
          </Text>
        </Group>

        <Box style={{ zIndex: 1 }}>
          <Title order={1} c="white" style={{ fontSize: "2.4rem", lineHeight: 1.15, maxWidth: 440 }}>
            Kelola operasional bisnis dalam satu platform.
          </Title>
          <Text mt="lg" c="rgba(255,255,255,.85)" maw={430}>
            Akuntansi, penjualan, pembelian, inventaris, pajak, fleet, dan SDM —
            terhubung di atas satu buku besar yang konsisten.
          </Text>
          <List
            mt="xl"
            spacing="sm"
            c="rgba(255,255,255,.92)"
            icon={
              <ThemeIcon size={22} radius="xl" variant="white" c="brand.7">
                <IconChartBar size={13} />
              </ThemeIcon>
            }
          >
            <List.Item icon={<ThemeIcon size={22} radius="xl" variant="white" c="brand.7"><IconChartBar size={13} /></ThemeIcon>}>Laporan keuangan real-time</List.Item>
            <List.Item icon={<ThemeIcon size={22} radius="xl" variant="white" c="brand.7"><IconReceipt2 size={13} /></ThemeIcon>}>PPN, PPh & e-Faktur Indonesia</List.Item>
            <List.Item icon={<ThemeIcon size={22} radius="xl" variant="white" c="brand.7"><IconShieldLock size={13} /></ThemeIcon>}>RBAC & autentikasi 2 faktor</List.Item>
          </List>
        </Box>

        <Text fz="xs" c="rgba(255,255,255,.6)" style={{ zIndex: 1 }}>
          © {new Date().getFullYear()} ERP Enterprise Suite
        </Text>
      </Box>

      {/* Form */}
      <Center style={{ flex: 1, padding: "24px" }}>
        <Box w={380} maw="100%">
          <Stack gap={4} mb="xl">
            <ThemeIcon size={48} radius="md" variant="light" color="brand" hiddenFrom="md">
              <IconBuildingWarehouse size={26} />
            </ThemeIcon>
            <Title order={2}>Selamat datang</Title>
            <Text c="dimmed" size="sm">
              Masuk untuk melanjutkan ke dasbor Anda.
            </Text>
          </Stack>

          <Paper radius="lg" p="xl" withBorder shadow="sm">
            <form onSubmit={handleSubmit}>
              <Stack>
                <TextInput
                  label="Username"
                  placeholder="admin"
                  size="md"
                  disabled={otpRequired}
                  {...form.getInputProps("username")}
                />
                <PasswordInput
                  label="Password"
                  placeholder="••••••••"
                  size="md"
                  disabled={otpRequired}
                  {...form.getInputProps("password")}
                />
                {otpRequired && (
                  <TextInput
                    label="Kode OTP (2FA)"
                    placeholder="123456"
                    description="Kode 6 digit dari aplikasi authenticator"
                    inputMode="numeric"
                    size="md"
                    autoFocus
                    {...form.getInputProps("otp")}
                  />
                )}
                <Button type="submit" fullWidth mt="sm" size="md" loading={loading}>
                  {otpRequired ? "Verifikasi & Masuk" : "Masuk"}
                </Button>
              </Stack>
            </form>
          </Paper>

          <Text ta="center" size="xs" c="dimmed" mt="lg">
            Default demo: admin / admin123
          </Text>
        </Box>
      </Center>
    </Flex>
  );
}
