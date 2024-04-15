import { createClient } from "@/utils/supabase/server";
import { redirect } from "next/navigation";
import StatementForm from "../_components/form";

export default async function ProtectedPage() {
  const supabase = createClient();

  const { data: { user } } = await supabase.auth.getUser();

  if (!user) {
    return redirect("/login");
  }

  return (
    <div className="animate-in flex-1 flex flex-col gap-8 w-full px-4">
      <h2 className="font-bold text-4xl mb-4 text-center">Дансны хуулга нэмэх</h2>
      <div className="flex gap-6 items-start flex-1 justify-center">
        <StatementForm />
      </div>
    </div>
  );
}
