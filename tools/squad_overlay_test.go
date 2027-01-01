// Compiled only by the balance test overlay. Never enables bots in live party rooms.
package sim

import (
	"encoding/json"
	"os"
	"sync"
	"testing"

	"github.com/luyuan-cpp/linghudazhuozhan-server-battle/internal/protocol"
)

type squadMatch struct {
	Seed, A, B                                       string
	Winner, Tick, FirstTrap, FirstOut, Saves, Remote int
	Cast                                             [2]bool
	Coins, XP                                        int
}

func TestSquadBalance(t *testing.T) {
	path := os.Getenv("LH_SQUADS")
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	var rows []squadMatch
	if err = json.Unmarshal(data, &rows); err != nil {
		t.Fatal(err)
	}
	jobs := make(chan *squadMatch)
	var wg sync.WaitGroup
	for range 4 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for d := range jobs {
				e := NewRoomEngine(protocol.CreateRoomReq{RoomID: d.Seed, Mode: "classic_pvp", MapID: "spring_town_01", Affix: "chain_fire", BotDifficulty: "normal",
					Players: []protocol.CreateRoomPlayer{{UserID: "a", TeamID: 1}, {UserID: "b", TeamID: 2}, {UserID: "c", TeamID: 1}, {UserID: "d", TeamID: 2}}})
				e.localAdaptCD = 999
				for i, p := range e.players {
					p.Connected, p.IsBot = true, true
					e.initBotPersona(p, []string{d.A, d.B, "trickster", "trickster"}[i])
				}
				// Check every 350 ms, leave a response window for the second player.
				send := func(p *playerState, cmd string) bool {
					return e.ApplyCommand(p.UserID, protocol.ClientCommand{Cmd: cmd, Seq: p.LastSeq + 1})
				}
				for e.Tick < 181*TickRateHz {
					if e.Tick%7 == 0 {
						for _, p := range e.players {
							mate := e.partnerLocked(p)
							if p.State != "alive" {
								continue
							}
							if mate.State == "trapped" && mate.TrappedSec <= TrappedTTL-0.25 && p.Needles > 0 && send(p, "rescue") {
								d.Remote++
							}
							ready, _, _ := e.powerStatusLocked(p)
							if !ready {
								continue
							}
							s := e.powers[p.TeamID]
							if s.Caller == mate.UserID && s.Deadline-e.Tick <= comboWindow-7 {
								send(p, "combo")
							}
							if s.Caller == "" && (p.TeamID == 1 && p == e.players[0] || p.TeamID == 2 && p == e.players[1]) {
								// Rusher opens at first opportunity. Farmer waits for 16s or a rescue.
								if []string{d.A, d.B}[p.TeamID-1] == "rusher" || e.Tick >= 16*TickRateHz || s.Charged {
									send(p, "combo")
								}
							}
						}
					}
					done := e.Step()
					for _, p := range e.players {
						if d.FirstTrap == 0 && p.State == "trapped" {
							d.FirstTrap = e.Tick
						}
						if d.FirstOut == 0 && p.State == "dead" {
							d.FirstOut = e.Tick
						}
					}
					if done {
						break
					}
				}
				d.Tick, d.Winner = e.Tick, e.WinnerTeam
				for _, p := range e.players {
					p.IsBot = false
					d.Saves += p.Rescues
					d.Cast[p.TeamID-1] = e.powers[p.TeamID].Used
				}
				result, ok := e.BuildSettlementOnce()
				if !ok || len(result.Players) != 4 {
					t.Errorf("no settlement for %s", d.Seed)
					continue
				}
				for _, p := range result.Players {
					d.Coins += p.CoinsEarned
					d.XP += p.PassXP
				}
			}
		}()
	}
	for i := range rows {
		jobs <- &rows[i]
	}
	close(jobs)
	wg.Wait()
	data, err = json.Marshal(rows)
	if err != nil {
		t.Fatal(err)
	}
	if err = os.WriteFile(path, data, 0600); err != nil {
		t.Fatal(err)
	}
}
