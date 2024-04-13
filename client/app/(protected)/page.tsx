import { createClient } from "@/utils/supabase/server";
import Link from "next/link";
import { redirect } from "next/navigation";

export default async function Index() {
  const supabase = createClient();

  const {
    data: { user },
  } = await supabase.auth.getUser();

  if (!user) {
    return redirect("/login");
  }

  return (
    <div className="animate-in flex-1 flex flex-col gap-20 max-w-4xl px-3">
      <main className="flex-1 flex flex-col gap-6">
        <h2 className="font-bold text-4xl mb-4">Welcome to FIN-SIGHT</h2>

        <div>
          <h3 className="font-bold text-2xl my-4">What is FIN-SIGHT?</h3>
          <p>
            FIN-SIGHT is a financial statement analyzer that helps you to
            understand your financial statements better.
          </p>
          <h3 className="font-bold text-2xl my-4">Bank statement analyzer</h3>
          <p>
            Click <Link href="/statement" className=" underline font-bold text-blue-500">here</Link> to upload your bank
            statements.
            Analyze your bank statements to understand your spending habits
            better.
          </p>

          <h3 className="font-bold text-2xl my-4">Income calculator</h3>
          <p>
            Click <Link href="/income" className="underline font-bold text-blue-500">here</Link> to calculate your income.
            Analyze your income to understand your income sources better.
          </p>

          <h3 className="font-bold text-2xl my-4">Expense calculator</h3>
          <p>
            Click <Link href="/expense" className="underline font-bold text-blue-500">here</Link> to calculate your expenses.
            Analyze your expenses to understand your spending habits better.
          </p>
        </div>
      </main>
    </div>
  );
}
