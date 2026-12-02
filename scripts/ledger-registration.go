// Run from the pinned NextLedger app module. Operator-only synthetic registration.
package main
import("crypto/ed25519";"crypto/rand";"crypto/x509";"encoding/hex";"encoding/json";"fmt";"log";"os";"path/filepath";"github.com/human-centered-computing/NextLedger/app/ledger")
func must(err error){if err!=nil{log.Fatal(err)}}
func main(){if len(os.Args)!=3{log.Fatal("usage: ledger-registration <private-ledger-runtime> <private-binding-dir>")};lab,out:=os.Args[1],os.Args[2];must(os.MkdirAll(out,0700))
 if _,err:=os.Stat(filepath.Join(out,"register.json"));err==nil{fmt.Println("Existing source registration retained");return}
 if _,err:=os.Stat(filepath.Join(out,"source.pk8"));err==nil{log.Fatal("Incomplete existing binding; refuse key overwrite")}
 b,err:=os.ReadFile(filepath.Join(lab,"manifest.json"));must(err);var manifest struct{Chain string `json:"chain_id"`};must(json.Unmarshal(b,&manifest))
 admin,err:=os.ReadFile(filepath.Join(lab,"client/admin.key"));must(err);if len(admin)!=64{log.Fatal("invalid synthetic administrator key")}
 pub,private,err:=ed25519.GenerateKey(rand.Reader);must(err);der,err:=x509.MarshalPKCS8PrivateKey(private);must(err)
 event:=make([]byte,32);_,err=rand.Read(event);must(err)
 payload:=ledger.Payload{Version:1,ChainID:manifest.Chain,Kind:ledger.Register,EventID:hex.EncodeToString(event),Name:"nextcontribution",PublicKey:hex.EncodeToString(pub)}
 wire,err:=ledger.Sign(payload,admin);must(err)
 info,_:=json.Marshal(map[string]any{"chainId":manifest.Chain,"publicKeyHex":hex.EncodeToString(pub)})
 must(os.WriteFile(filepath.Join(out,"source.pk8"),der,0600));must(os.WriteFile(filepath.Join(out,"registration.json"),info,0600));must(os.WriteFile(filepath.Join(out,"register.json"),wire,0600))
 fmt.Println("Dedicated source key and administrator-signed registration prepared; no administrator key copied")}
