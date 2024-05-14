import { createClient } from "@/utils/supabase/server";
import { redirect } from "next/navigation";
import FormWrapper from "../_components/form-wrapper";

export default async function ProtectedPage() {
  const supabase = createClient();

  const { data: { user } } = await supabase.auth.getUser();

  if (!user) {
    return redirect("/login");
  }

  return (
    <FormWrapper />
  );
}
