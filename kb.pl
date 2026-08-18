% mollytea drinks knowledge base

% facts

merch(diffuser).
merch(tumbler).
merch(bag).
merch(sachet).
merch(plushie).

matcha(matcha_jasmine_salted_cheese).
matcha(matcha_white_champaca_salted_cheese).

milk_tea(premium_jasmine_milk_tea).
milk_tea(osmanthus_milk_tea).
milk_tea(white_champaca_milk_tea).
milk_tea(gardenia_milk_tea).
milk_tea(premium_jasmine_apple_milk_tea).

fruit_tea(premium_jasmine_apple_milk_tea).
fruit_tea(premium_jasmine_mango_coconut_tea).
fruit_tea(premium_jasmine_citrus).

topping(pecan).
topping(sago).
topping(boba).

% rules

fruity_milk_tea(X) :- milk_tea(X), fruit_tea(X).

food(X) :- matcha(X).
food(X) :- milk_tea(X).
food(X) :- fruit_tea(X).
food(X) :- topping(X).

drink(X) :- matcha(X).
drink(X) :- milk_tea(X).
drink(X) :- fruit_tea(X).

% prove functions

prove(fruity_milk_tea(X), Clauses, BoolLog) :-
    (
        milk_tea(X) ->
        Milk = "True";
        Milk = "False"
    ),
    (
        fruit_tea(X) ->
        Fruit = "True";
        Fruit = "False"
    ),
    (
        Milk = "True",
        Fruit = "True" ->
        FruitMilk = "True";
        FruitMilk = "False"
    ),
    Clauses = ["fruity_milk_tea", "milk_tea", "fruit_tea"],
    BoolLog = [FruitMilk, Milk, Fruit].

