# C5-DIPLOTEXT — Speech and response label provenance

ANALYST C5e under 14a. Implementers consume **client/spec only**.
Computational family; isolated additive suite. Identities, enum data and areas:
[c5e-diplo.json](../c5e-diplo.json); scope and detailed call catalog:
[c5e-contract.md](../c5e-contract.md).

CORPUS names the C4j-selected installed source; CORPUS-public names public DLL
source; DATA is a retained receipt or explicit adapter policy; BINARY is a bounded
static area. UNKNOWN rules have a measurement proposal and no passing vectors.
Each resolved group has at least three distinct stimuli; each family has at least
ten vectors. Viewport/scale fields satisfy the shared schema and do not qualify
pixels. Vectors validate document structure and references, not game or UI execution.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C5-DIPLOTEXT-01 | CORPUS-public | VP.DiploAI:34875-34885,38025-38028,41942-41950; VP.Requests:424-429; VP.Engine:276 | The DLL resolves a diplomatic response before calling the executable: GetDiploTextFromTag obtains a localized String through Game.GetDiploResponse and passes its toUTF8 text. The callback API is const char* speech plus animation/data, not a key-and-arguments tuple. Optional diagnostic key/argument provenance is separate metadata. Embedded unresolved TXT_KEY fragments must not be reinterpreted or replaced in the client. |
| C5-DIPLOTEXT-02 | CORPUS | VP.Discussion:265,461-467,561-583; VP.DiscussionXML:8-12; EUI.RootXML:28; EUI.Trade:356,380,825-849,964-966 | For the observed discussion states the speech control receives the callback text directly; trade DiscussionText does likewise. Response labels use the original Locale.ConvertTextKey calls or XML String localization. State12 Back is TXT_KEY_BACK_BUTTON; root Back is TXT_KEY_GOODBYE_BUTTON. State13/28/30 label keys and order are cataloged in c5e-contract. Do not derive labels from choice numbers or use the XML placeholder response labels after the Lua handler has hidden/reset them. |
| C5-DIPLOTEXT-03 | DATA | DATA.CL5 canonical.dialogs; CL5.canonical /core/pending_dialogs; CL5.localization | Use descriptor.native_message for the two recorded T128 speeches. legal.diplomacy.message on trade includes a host-added Offered items suffix, which is not original leader speech. The first recorded formatted message retains TXT_KEY_CIV_NETHERLANDS_SHORT_DESC inside the sentence; resolved=true means the response lookup succeeded, not that every inserted argument was separately localized. The retained en_US response labels are snapshot data, not a rendered reference. |
| C5-DIPLOTEXT-99 | UNKNOWN | Q-C5E-TEXT; MEASURE-C5E-TEXT | Native behavior for overlong/unterminated callback strings, other locales, live rendered fonts/wrapping and unresolved argument substitution is not qualified. Proposal: compare copied callback UTF-8, descriptor provenance and original rendered speech/labels using bounded authorized text fixtures and the actual loaded locale. Never repair the recorded sentence by guessing a civilization name. |
