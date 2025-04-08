import { BANKS } from "@/app/(protected)/statement/validations"
import { Avatar, AvatarFallback, AvatarImage } from "./ui/avatar"

interface TLogos extends Record<string, JSX.Element> { }

export const Logos: TLogos = {
    tdb: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/tdb.png" alt="tdb_bank" />
        <AvatarFallback>TDB</AvatarFallback>
    </Avatar>,
    tdb_qr: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/tdb.png" alt="tdb_qr_bank" />
        <AvatarFallback>TDB</AvatarFallback>
    </Avatar>,
    tdb_no_qr: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/tdb.png" alt="tdb_qr_bank" />
        <AvatarFallback>TDB</AvatarFallback>
    </Avatar>,
    "ХУДАЛДАА ХӨГЖЛИЙН БАНК": <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/tdb.png" alt="tdb_qr_bank" />
        <AvatarFallback>TDB</AvatarFallback>
    </Avatar>,
    "ХААН БАНК": <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/khan.png" alt="kb_bank" />
        <AvatarFallback>KB</AvatarFallback>
    </Avatar>,
    kb: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/khan.png" alt="kb_bank" />
        <AvatarFallback>KB</AvatarFallback>
    </Avatar>,
    kb_ib: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/khan.png" alt="kb_ib_bank" />
        <AvatarFallback>KB</AvatarFallback>
    </Avatar>,
    kb_kiosk: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/khan.png" alt="kb_kiosk_bank" />
        <AvatarFallback>KB</AvatarFallback>
    </Avatar>,
    kb_kiosk2: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/khan.png" alt="kb_kiosk_bank" />
        <AvatarFallback>KB</AvatarFallback>
    </Avatar>,
    golomt: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/golomt.jpg" alt="golomt_bank" />
        <AvatarFallback>Golomt</AvatarFallback>
    </Avatar>,
    golomt_pos: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/golomt.jpg" alt="golomt_bank" />
        <AvatarFallback>Golomt</AvatarFallback>
    </Avatar>,
    golomt_digital: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/golomt.jpg" alt="golomt_bank" />
        <AvatarFallback>Golomt</AvatarFallback>
    </Avatar>,
    "ГОЛОМТ БАНК": <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/golomt.jpg" alt="golomt_bank" />
        <AvatarFallback>Golomt</AvatarFallback>
    </Avatar>,
    xac: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/xac.png" alt="xac_bank" />
        <AvatarFallback>Xac</AvatarFallback>
    </Avatar>,
    "ХАС БАНК": <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/xac.png" alt="xac_bank" />
        <AvatarFallback>Xac</AvatarFallback>
    </Avatar>,
    arig: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/arig.png" alt="state_bank" />
        <AvatarFallback>Arig</AvatarFallback>
    </Avatar>,
    "АРИГ БАНК": <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/arig.png" alt="state_bank" />
        <AvatarFallback>Arig</AvatarFallback>
    </Avatar>,
    sb: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/state.png" alt="state_bank" />
        <AvatarFallback>State</AvatarFallback>
    </Avatar>,
    sb_mini: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/state.png" alt="state_bank" />
        <AvatarFallback>State</AvatarFallback>
    </Avatar>,
    "ТӨРИЙН БАНК": <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/state.png" alt="state_bank" />
        <AvatarFallback>State</AvatarFallback>
    </Avatar>,
    capitron: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/capitron.png" alt="capitron_bank" />
        <AvatarFallback>Capitron</AvatarFallback>
    </Avatar>,
    "КАПИТРОН БАНК": <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/capitron.png" alt="capitron_bank" />
        <AvatarFallback>Capitron</AvatarFallback>
    </Avatar>,
    chinggis: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/chinggis.png" alt="chinggis_bank" />
        <AvatarFallback>Chinggis</AvatarFallback>
    </Avatar>,
    "ЧИНГИС БАНК": <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/chinggis.png" alt="chinggis_bank" />
        <AvatarFallback>Chinggis</AvatarFallback>
    </Avatar>,
    mbank: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/mbank.png" alt="mbank_bank" />
        <AvatarFallback>Mbank</AvatarFallback>
    </Avatar>,
    "М БАНК": <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/mbank.png" alt="mbank_bank" />
        <AvatarFallback>Mbank</AvatarFallback>
    </Avatar>,
    trans: <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/trans.png" alt="trans_bank" />
        <AvatarFallback>Trans</AvatarFallback>
    </Avatar>,
    "TРАНС БАНК": <Avatar className="h-6 w-6">
        <AvatarImage src="/logos/banks/trans.png" alt="trans_bank" />
        <AvatarFallback>Trans</AvatarFallback>
    </Avatar>,
}