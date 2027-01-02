// Test overlay only. Production servers never load this file.
package sim

import (
	"encoding/json"
	"os"
	"sync"
	"testing"

	"github.com/luyuan-cpp/linghudazhuozhan-server-battle/internal/protocol"
)

type practiceCase struct {
	Code, Affix, Difficulty, A, B                       string
	Seconds, Winner, Tick, FirstTrap, FirstOut, Rescues int
	Cast                                                [2]bool
}

func TestPracticeSeries(t *testing.T) {
	path := os.Getenv("LH_PRACTICE_CASES")
	b, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	var rows []practiceCase
	if err = json.Unmarshal(b, &rows); err != nil {
		t.Fatal(err)
	}
	jobs := make(chan *practiceCase)
	var wg sync.WaitGroup
	for range 2 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for m := range jobs {
				e := NewRoomEngine(protocol.CreateRoomReq{RoomID: "training", Mode: "classic_pvp", MapID: "spring_town_01", Affix: m.Affix, BotDifficulty: m.Difficulty,
					Players:  []protocol.CreateRoomPlayer{{UserID: "a", TeamID: 1}, {UserID: "b", TeamID: 1}},
					Practice: &protocol.PracticeRules{Code: m.Code, Seconds: m.Seconds, Persona: m.B}})
				if !e.squad || len(e.players) != 4 {
					t.Error("unexpected roster")
					continue
				}
				e.localAdaptCD = 999
				for _, p := range e.players[:2] {
					p.Connected, p.IsBot = true, true
					e.initBotPersona(p, m.A)
				}
				for e.Tick <= m.Seconds*TickRateHz {
					done := e.Step()
					for _, p := range e.players {
						if p.State == "trapped" && m.FirstTrap == 0 {
							m.FirstTrap = e.Tick
						}
						if p.State == "dead" && m.FirstOut == 0 {
							m.FirstOut = e.Tick
						}
					}
					if done {
						break
					}
				}
				if e.Phase != "finished" {
					t.Errorf("overtime %s", m.Code)
				}
				m.Tick, m.Winner = e.Tick, e.WinnerTeam
				m.Cast = [2]bool{e.powers[1].Used, e.powers[2].Used}
				for _, p := range e.players {
					m.Rescues += p.Rescues
				}
			}
		}()
	}
	for i := range rows {
		jobs <- &rows[i]
	}
	close(jobs)
	wg.Wait()
	out, err := json.Marshal(rows)
	if err != nil {
		t.Fatal(err)
	}
	if err = os.WriteFile(path, out, 0600); err != nil {
		t.Fatal(err)
	}
}
