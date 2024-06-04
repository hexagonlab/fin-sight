import { redirect } from "next/navigation";
import { SubmitButton } from "./submit-button";
import { Card } from "@/components/ui/card";
import { Icons } from "@/components/icons";
import { signIn } from "@/auth";

export default function Login() {
  const signInAction = async () => {
    "use server";

    await signIn("keycloak")

    return redirect("/");
  };

  return (
    <div className="flex-1 flex flex-col w-full px-8 sm:max-w-3xl justify-center gap-2">
      <Card className="grid grid-cols-2 gap-4 p-8">
          <div className="flex flex-col">
            {<Icons.logo className=" -mx-10 h-10"/>}
            <div className="flex-1"></div>
            <div className="text-xs">TITAN CRA CIB LLC</div>
          </div>
          <form className="animate-in flex-1 flex flex-col w-full justify-center gap-2 text-foreground">
            <h2 className="text-3xl font-bold mb-4">нэвтрэх</h2>
            <SubmitButton
              formAction={signInAction}
              className="bg-foreground rounded-full text-sm font-semibold px-6 py-3 text-background mb-2 hover:bg-brand"
              pendingText="Нэвтэрч байна..."
            >
              Login with KeyCloak
            </SubmitButton>
          </form>
      </Card>
    </div>
  );
}
