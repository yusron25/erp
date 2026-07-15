import { useState } from "react";
import {
  Card,
  Group,
  Stack,
  Text,
  Button,
  Badge,
  TextInput,
  Image,
  Code,
  ThemeIcon,
  Alert,
} from "@mantine/core";
import { IconShieldLock, IconShieldCheck } from "@tabler/icons-react";
import { notifications } from "@mantine/notifications";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/api";

export function TwoFactorCard() {
  const qc = useQueryClient();
  const [setup, setSetup] = useState<{ qr: string; secret: string } | null>(null);
  const [code, setCode] = useState("");
  const [disabling, setDisabling] = useState(false);

  const { data: status, isLoading } = useQuery({
    queryKey: ["2fa-status"],
    queryFn: async () => (await api.get("/auth/2fa/status/")).data,
  });
  const enabled = status?.enabled;

  const setupMut = useMutation({
    mutationFn: async () => (await api.post("/auth/2fa/setup/")).data,
    onSuccess: (d) => setSetup({ qr: d.qr, secret: d.secret }),
    onError: () => notifications.show({ color: "red", message: "Gagal memulai setup 2FA" }),
  });

  const verifyMut = useMutation({
    mutationFn: async () => api.post("/auth/2fa/verify/", { code }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["2fa-status"] });
      setSetup(null);
      setCode("");
      notifications.show({ color: "teal", message: "2FA berhasil diaktifkan" });
    },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Kode salah" }),
  });

  const disableMut = useMutation({
    mutationFn: async () => api.post("/auth/2fa/disable/", { code }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["2fa-status"] });
      setDisabling(false);
      setCode("");
      notifications.show({ color: "teal", message: "2FA dinonaktifkan" });
    },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Kode salah" }),
  });

  return (
    <Card withBorder radius="md" padding="lg">
      <Group mb="sm">
        <ThemeIcon size={40} radius="md" variant="light" color={enabled ? "teal" : "gray"}>
          {enabled ? <IconShieldCheck size={22} /> : <IconShieldLock size={22} />}
        </ThemeIcon>
        <Stack gap={0}>
          <Text fw={700}>Autentikasi Dua Faktor (2FA)</Text>
          <Text size="xs" c="dimmed">Keamanan tambahan via aplikasi authenticator (Google Authenticator, dll.)</Text>
        </Stack>
        <Badge ml="auto" color={enabled ? "teal" : "gray"} variant="light">
          {isLoading ? "…" : enabled ? "Aktif" : "Nonaktif"}
        </Badge>
      </Group>

      {!enabled && !setup && (
        <Button mt="sm" loading={setupMut.isPending} onClick={() => setupMut.mutate()}>
          Aktifkan 2FA
        </Button>
      )}

      {!enabled && setup && (
        <Stack mt="sm">
          <Alert color="indigo" variant="light">
            Pindai QR ini dengan aplikasi authenticator, lalu masukkan kode 6 digit untuk konfirmasi.
          </Alert>
          <Group align="flex-start">
            <Image src={setup.qr} w={160} h={160} alt="QR 2FA" />
            <Stack gap="xs">
              <Text size="sm">Atau masukkan kunci manual:</Text>
              <Code>{setup.secret}</Code>
              <TextInput
                label="Kode dari aplikasi"
                placeholder="123456"
                value={code}
                onChange={(e) => setCode(e.currentTarget.value)}
                w={180}
              />
              <Group>
                <Button loading={verifyMut.isPending} onClick={() => verifyMut.mutate()}>Verifikasi</Button>
                <Button variant="default" onClick={() => { setSetup(null); setCode(""); }}>Batal</Button>
              </Group>
            </Stack>
          </Group>
        </Stack>
      )}

      {enabled && !disabling && (
        <Button mt="sm" color="red" variant="light" onClick={() => setDisabling(true)}>
          Nonaktifkan 2FA
        </Button>
      )}

      {enabled && disabling && (
        <Stack mt="sm" maw={260}>
          <TextInput
            label="Masukkan kode 2FA untuk konfirmasi"
            placeholder="123456"
            value={code}
            onChange={(e) => setCode(e.currentTarget.value)}
          />
          <Group>
            <Button color="red" loading={disableMut.isPending} onClick={() => disableMut.mutate()}>Nonaktifkan</Button>
            <Button variant="default" onClick={() => { setDisabling(false); setCode(""); }}>Batal</Button>
          </Group>
        </Stack>
      )}
    </Card>
  );
}
