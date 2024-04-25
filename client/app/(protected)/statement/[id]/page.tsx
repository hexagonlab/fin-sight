import { createClient } from "@/utils/supabase/server";
import { redirect } from "next/navigation";
import { getStatement } from "../actions/statement";
import { toast } from "sonner";
import { DataTable } from "@/components/ui/data-table/data-table";
import { txnsColumns } from "../_components/txns-columns";
import ExpenseCard from "../_components/expense-card";
import IncomeCard from "../_components/income-card";
import { Expense, Fee, Income, Transaction } from "../validations";
import Overview from "../_components/overview";
import BusinessCard from "../_components/business-card";

export default async function ProtectedPage({ params: { id } }: { params: { id: number } }) {
  const supabase = createClient();

  const { data: { user } } = await supabase.auth.getUser();

  if (!user) {
    return redirect("/login");
  }

  const { data, error } = await getStatement(id);

  if (error) {
    toast.error(error);
  }

  const statement = data.statement;
  const txns = statement.transactions as Transaction[];
  const expenses = data.expenses as Expense[];
  const incomes = data.incomes as Income[];
  const fees = data.fees as Fee[];

  return (
    <div className="animate-in flex-1 flex flex-col gap-8 w-full px-4 items-center">
      <h2 className="font-bold text-4xl mb-4 text-center">Тайлан</h2>
      <div className="flex flex-col gap-6 items-center max-w-6xl">
        <div className="grid grid-cols-3 gap-6 w-full">
          <IncomeCard data={incomes} />
          <ExpenseCard data={expenses} />
          <BusinessCard businessType="Онлайн худалдаа" />
        </div>
        <Overview incomes={incomes} expenses={expenses} fees={fees} />
        <DataTable columns={txnsColumns} data={txns} />
      </div>
    </div >
  );
}
