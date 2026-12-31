// Injected only via go test -overlay. No simulation hooks in the release binary.
package sim

import (
	"encoding/json"
	"os"
	"sync"
	"testing"

	"github.com/luyuan-cpp/linghudazhuozhan-server-battle/internal/protocol"
)

type duel struct {
	Seed, A, B, Affix       string
	Winner, Tick, FirstTrap int
	Coins, XP               [2]int
}

func TestMonteCarlo(t *testing.T) {
	path := os.Getenv("LH_DUELS")
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	var duels []duel
	if err = json.Unmarshal(data, &duels); err != nil {
		t.Fatal(err)
	}
	var wg sync.WaitGroup
	jobs := make(chan *duel)
	for range 6 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for d := range jobs {
				e := NewRoomEngine(protocol.CreateRoomReq{RoomID: d.Seed, Mode: "classic_pvp", Affix: d.Affix, BotDifficulty: "normal", Players: []protocol.CreateRoomPlayer{{UserID: "a", TeamID: 1}, {UserID: "b", TeamID: 2}}})
				// Keep the sampled opening personas independent of the human habit coach.
				e.localAdaptCD = 999
				for i, s := range []string{d.A, d.B} {
					e.players[i].IsBot = true
					e.initBotPersona(e.players[i], s)
				}
				for e.Tick < 181*TickRateHz {
					done := e.Step()
					if d.FirstTrap == 0 && (e.players[0].State == "trapped" || e.players[1].State == "trapped") {
						d.FirstTrap = e.Tick
					}
					if done {
						break
					}
				}
				d.Tick, d.Winner = e.Tick, e.WinnerTeam
				// Price the same actions through the real player settlement code, offline only.
				for _, p := range e.players {
					p.IsBot = false
				}
				result, ok := e.BuildSettlementOnce()
				if !ok || len(result.Players) != 2 {
					t.Errorf("unfinished %s", d.Seed)
					continue
				}
				for i, p := range result.Players {
					d.Coins[i] = p.CoinsEarned
					d.XP[i] = p.PassXP
				}
			}
		}()
	}
	for i := range duels {
		jobs <- &duels[i]
	}
	close(jobs)
	wg.Wait()
	data, err = json.Marshal(duels)
	if err != nil {
		t.Fatal(err)
	}
	if err = os.WriteFile(path, data, 0600); err != nil {
		t.Fatal(err)
	}
}
