#pragma once

struct Cl4Notification {
    int id, type, data, extra, player, x, y;
    std::string text, summary;
    Cl4Notification(int id_, NotificationTypes type_, const char* text_, const char* summary_, int data_, int extra_, PlayerTypes player_, int x_, int y_)
        : id(id_), type(type_), data(data_), extra(extra_), player(player_), x(x_), y(y_), text(text_ ? text_ : ""), summary(summary_ ? summary_ : "") {}
    std::string json() const {
        return "{\"id\":" + num(id) + ",\"type\":" + num(type) + ",\"text\":" + jstr(text)
            + ",\"summary\":" + jstr(summary) + ",\"data\":" + num(data) + ",\"extra\":" + num(extra)
            + ",\"player\":" + num(player) + ",\"x\":" + num(x) + ",\"y\":" + num(y) + "}";
    }
};
