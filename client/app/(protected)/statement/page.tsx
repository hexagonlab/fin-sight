import { createClient } from "@/utils/supabase/server";
import { redirect } from "next/navigation";
import { getStatements } from "./actions/statement";
import { stsColumns } from "./_components/statements-columns";
import { DataTable } from "@/components/ui/data-table/data-table";

export default async function ProtectedPage() {
  const supabase = createClient();

  const { data: { user } } = await supabase.auth.getUser();

  if (!user) {
    return redirect("/login");
  }

  const { data: statements, error } = await getStatements();

  return (
    <div className="animate-in flex-1 flex flex-col gap-8 w-full px-4">
      <h2 className="font-bold text-4xl mb-4 text-center">Тайлангууд</h2>
      <div className="flex gap-6 items-start flex-1 justify-center">
        <DataTable columns={stsColumns} data={statements} />
      </div>
    </div>
  );
}
